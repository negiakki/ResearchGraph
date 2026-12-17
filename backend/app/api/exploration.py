import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.models.exploration import (
    BrowseParams, CategoryCount, CompareRequest, CompareResult, ErrorResponse, GraphOptions,
    GraphResult, Paper, PaperId, PaperPage, RelatedParams, RelatedResult, SearchGraphRequest,
    SearchRequest, SearchResult, Stats,
)
from app.services.search.graph import build_graph, paper_graph
from app.services.search.retrieval import Retrieval

router = APIRouter(prefix="/api")
NOT_FOUND = {404: {"model": ErrorResponse, "description": "Paper does not exist"}}
UNAVAILABLE = {503: {"model": ErrorResponse, "description": "Vector index or query embedding unavailable"}}


def retrieval(request: Request) -> Retrieval:
    return request.app.state.retrieval


Service = Annotated[Retrieval, Depends(retrieval)]


@router.get("/stats", tags=["Catalog"])
def stats(service: Service) -> Stats:
    """Report catalog coverage and availability of the loaded vector snapshot."""
    return service.stats()


@router.get("/categories", tags=["Catalog"])
def categories(service: Service) -> list[CategoryCount]:
    """List primary arXiv categories and their paper counts."""
    return service.papers.summary()[0]


@router.get("/papers", tags=["Catalog"])
def papers(params: Annotated[BrowseParams, Query()], service: Service) -> PaperPage:
    """Browse papers by publication date, newest first."""
    return service.papers.page(params)


@router.get("/papers/{paper_id}", tags=["Catalog"], responses=NOT_FOUND)
def paper(paper_id: PaperId, service: Service) -> Paper:
    """Look up complete metadata by internal paper ID."""
    return service.paper(paper_id)


@router.post("/search", tags=["Search"], responses=UNAVAILABLE)
async def search(params: SearchRequest, service: Service) -> SearchResult:
    """Rank filtered papers by cosine, lexical BM25, or reciprocal rank fusion."""
    if params.mode == "keyword":
        return await asyncio.to_thread(service.keyword, params)
    if params.mode == "hybrid":
        return await service.hybrid(params)
    return await service.semantic(params)


@router.post("/search/compare", tags=["Search"], responses=UNAVAILABLE)
async def compare(params: CompareRequest, service: Service) -> CompareResult:
    """Return both rankings and timings for the same query and filters."""
    keyword = await asyncio.to_thread(service.keyword, params)
    semantic = await service.semantic(params)
    return CompareResult(semantic=semantic, keyword=keyword)


@router.get("/papers/{paper_id}/related", tags=["Search"], responses=NOT_FOUND | UNAVAILABLE)
def related(paper_id: PaperId, params: Annotated[RelatedParams, Query()], service: Service) -> RelatedResult:
    """Find neighbours using the stored paper vector, without an API embedding call."""
    results = service.related(paper_id, params)
    return RelatedResult(paper_id=paper_id, results=results, result_count=len(results))


@router.post("/graph/search", tags=["Graph"], responses=UNAVAILABLE)
async def landscape(params: SearchGraphRequest, service: Service) -> GraphResult:
    """Return a Cytoscape.js graph of cosine links among semantic search results."""
    results = await service.semantic(CompareRequest(
        query=params.query, categories=params.categories, year_from=params.year_from,
        year_to=params.year_to, top_k=params.node_count,
    ))
    if "min_similarity" not in params.model_fields_set:
        params = params.model_copy(update={"min_similarity": service.graph_min_similarity})
    return await asyncio.to_thread(
        build_graph, service, results.results, params, cache_hit=results.cache_hit,
    )


@router.get("/graph/paper/{paper_id}", tags=["Graph"], responses=NOT_FOUND | UNAVAILABLE)
def neighborhood(paper_id: PaperId, params: Annotated[GraphOptions, Query()],
                 service: Service, request: Request) -> GraphResult:
    """Return a semantic graph centered on a catalog paper."""
    if "min_similarity" not in request.query_params:
        params = params.model_copy(update={"min_similarity": service.graph_min_similarity})
    return paper_graph(service, paper_id, params)
