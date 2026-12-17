import asyncio
from pathlib import Path
from time import perf_counter
from zipfile import BadZipFile

import numpy as np
from numpy.typing import NDArray

from app.db.papers import PaperRepository
from app.models.exploration import CompareRequest, Filters, Paper, RankedPaper, RelatedParams, SearchResult, Sort, Stats
from app.services.embeddings.index import Index
from app.services.search.query_cache import QueryEmbeddings, SearchUnavailable


class PaperNotFound(LookupError):
    pass


def ranked(pairs: list[tuple[Paper, float]]) -> list[RankedPaper]:
    return [
        RankedPaper(rank=rank, paper=paper, score=score)
        for rank, (paper, score) in enumerate(pairs, start=1)
    ]


class Retrieval:
    def __init__(self, papers: PaperRepository, path: Path, queries: QueryEmbeddings,
                 *, graph_min_similarity: float = 0.65, offline_inference: bool = False) -> None:
        self.papers = papers
        self.queries = queries
        self.graph_min_similarity = graph_min_similarity
        self.offline_inference = offline_inference
        self.index: Index | None = None
        self._rows: dict[int, int] = {}
        try:
            index = Index.load(path)
            if (index.model_id, index.dimension, index.embedding_space) != (
                queries.model_id, queries.dimension, queries.embedding_space,
            ):
                raise ValueError("Incompatible model or dimension")
            index.validate_mapping(papers.text_catalog())
        except (OSError, ValueError, KeyError, TypeError, EOFError, BadZipFile):
            return
        index.vectors.setflags(write=False)
        self.index = index
        self._rows = {int(paper_id): row for row, paper_id in enumerate(index.paper_ids)}

    def stats(self) -> Stats:
        categories, first, last = self.papers.summary()
        indexed_categories, publication_years = self.papers.indexed_distribution(self._rows.keys())
        return Stats(
            total_papers=sum(item.paper_count for item in categories),
            indexed_papers=len(self._rows), categories=categories, year_from=first, year_to=last,
            embedding_model=self.index.model_id if self.index is not None else None,
            embedding_dimension=self.index.dimension if self.index is not None else None,
            index_available=self.index is not None,
            graph_min_similarity=self.graph_min_similarity,
            indexed_categories=indexed_categories, publication_years=publication_years,
            offline_inference=self.index is not None and self.offline_inference,
        )

    def require_index(self) -> Index:
        if self.index is None:
            raise SearchUnavailable("The paper vector index is unavailable or invalid")
        return self.index

    def paper(self, paper_id: int) -> Paper:
        paper = self.papers.get(paper_id)
        if paper is None:
            raise PaperNotFound("Paper not found")
        return paper

    def vectors_for(self, paper_ids: list[int]) -> NDArray[np.float32]:
        index = self.require_index()
        try:
            rows = [self._rows[paper_id] for paper_id in paper_ids]
        except KeyError:
            raise SearchUnavailable("A selected paper is missing from the vector index") from None
        return index.vectors[rows]

    def _rank_vectors(
        self, vector: NDArray[np.float32], candidates: list[tuple[int, str]],
        limit: int, sort: Sort = "relevance", *, min_similarity: float = -1,
    ) -> list[RankedPaper]:
        index = self.require_index()
        if not candidates:
            return []
        rows = [self._rows[paper_id] for paper_id, _ in candidates]
        scores = np.clip(np.einsum("ij,j->i", index.vectors[rows], vector), -1, 1)
        scored = [
            (paper_id, date, float(score))
            for (paper_id, date), score in zip(candidates, scores, strict=True)
            if float(score) >= min_similarity
        ]
        scored.sort(key=lambda item: (-item[2], item[0]))
        if sort == "publication_date":
            scored.sort(key=lambda item: item[1], reverse=True)
        selected = scored[:limit]
        metadata = self.papers.by_ids([paper_id for paper_id, _, _ in selected])
        return ranked([
            (metadata[paper_id], score)
            for paper_id, _, score in selected
            if paper_id in metadata
        ])

    def _candidates(self, filters: Filters, excluded_id: int | None = None) -> list[tuple[int, str]]:
        return [
            (paper_id, date) for paper_id, date in self.papers.candidates(filters)
            if paper_id in self._rows and paper_id != excluded_id
        ]

    async def semantic(self, params: CompareRequest) -> SearchResult:
        started = perf_counter()
        self.require_index()
        candidates = await asyncio.to_thread(self._candidates, params)
        retrieval_ms = (perf_counter() - started) * 1000
        cache_hit = None
        embedding_ms = None
        results = []
        if candidates:
            vector, cache_hit, embedding_ms = await self.queries.get(params.query)
            ranking_started = perf_counter()
            results = await asyncio.to_thread(
                self._rank_vectors, vector, candidates, params.top_k, params.sort,
            )
            retrieval_ms += (perf_counter() - ranking_started) * 1000
        return SearchResult(
            query=params.query, mode="semantic", results=results, result_count=len(results),
            latency_ms=(perf_counter() - started) * 1000, retrieval_ms=retrieval_ms,
            embedding_ms=embedding_ms, cache_hit=cache_hit,
        )

    def keyword(self, params: CompareRequest) -> SearchResult:
        started = perf_counter()
        results = ranked(self.papers.keywords(params.query, params, params.sort, params.top_k))
        elapsed = (perf_counter() - started) * 1000
        return SearchResult(
            query=params.query, mode="keyword", results=results, result_count=len(results),
            latency_ms=elapsed, retrieval_ms=elapsed,
        )

    async def hybrid(self, params: CompareRequest) -> SearchResult:
        started = perf_counter()
        candidates = params.model_copy(update={"top_k": 50, "sort": "relevance"})
        semantic, keyword = await asyncio.gather(
            self.semantic(candidates), asyncio.to_thread(self.keyword, candidates),
        )
        papers: dict[int, Paper] = {}
        scores: dict[int, float] = {}
        for result in (semantic, keyword):
            for row in result.results:
                paper_id = row.paper.id
                papers[paper_id] = row.paper
                scores[paper_id] = scores.get(paper_id, 0.0) + 1 / (60 + row.rank)
        order = sorted(scores, key=lambda paper_id: (-scores[paper_id], paper_id))
        if params.sort == "publication_date":
            order.sort(key=lambda paper_id: papers[paper_id].published_at, reverse=True)
        results = ranked([(papers[i], scores[i]) for i in order[:params.top_k]])
        elapsed = (perf_counter() - started) * 1000
        return SearchResult(
            query=params.query, mode="hybrid", results=results, result_count=len(results),
            latency_ms=elapsed, retrieval_ms=max(0, elapsed - (semantic.embedding_ms or 0)),
            embedding_ms=semantic.embedding_ms, cache_hit=semantic.cache_hit,
        )

    def related(self, paper_id: int, params: RelatedParams) -> list[RankedPaper]:
        self.paper(paper_id)
        vector = self.vectors_for([paper_id])[0]
        return self._rank_vectors(
            vector, self._candidates(params, excluded_id=paper_id), params.top_k,
            min_similarity=params.min_similarity,
        )
