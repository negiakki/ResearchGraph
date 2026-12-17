import asyncio
import json
import sqlite3
from contextlib import asynccontextmanager, closing
from dataclasses import replace

import httpx
import numpy as np
import pytest

from app.core.config import Settings
from app.db.database import SCHEMA_PATH, initialize_database
from app.db.papers import PaperRepository
from app.main import create_app
from app.models.exploration import Filters, GraphResult, SearchResult
from app.services.embeddings.bharatgen import DIMENSION, MODEL_ID, BharatGenProvider
from app.services.embeddings.index import Index, input_hash, paper_input


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def corpus(tmp_path):
    settings = Settings(
        _env_file=None, database_path=tmp_path / "corpus.sqlite3",
        vector_index_path=tmp_path / "vectors.npz", query_cache_path=tmp_path / "query.sqlite3",
        bharatgen_api_key="unit-test-token",
    )
    papers = [
        ("Neural robotics", "Learning for robots", "cs.RO", "2023-01-01T00:00:00Z", (1, 0)),
        ("Robot learning रोबोट", "Learning from demonstrations", "cs.AI", "2024-04-01T00:00:00Z", (1, 0)),
        ("Visual robot grasping", "Grasping and learning", "cs.RO", "2024-01-01T00:00:00Z", (0.8, 0.6)),
        ("Phishing defenses", "Detecting malicious URLs", "cs.CR", "2024-02-01T00:00:00Z", (0, 1)),
        ("Algorithm design", "Data structure theory", "cs.DS", "2023-02-01T00:00:00Z", (-1, 0)),
    ]
    initialize_database(settings.database_path)
    with closing(sqlite3.connect(settings.database_path)) as db, db:
        db.executemany(
            """
            INSERT INTO papers (source, external_id, title, abstract, authors_json,
                 primary_category, published_at, original_url)
            VALUES ('fixture', ?, ?, ?, '["Test Author"]', ?, ?, ?)
            """,
            [
                (str(i), title, abstract, category, date, f"https://example.invalid/{i}")
                for i, (title, abstract, category, date, _) in enumerate(papers, 1)
            ],
        )
    vectors = np.zeros((len(papers), DIMENSION), dtype=np.float32)
    vectors[:, :2] = [vector for _, _, _, _, vector in papers]
    Index(
        MODEL_ID, DIMENSION, np.arange(1, len(papers) + 1, dtype=np.int64), vectors,
        np.array([input_hash(paper_input(title, abstract)) for title, abstract, *_ in papers]),
        np.array(["2026-12-17T00:00:00Z"] * len(papers)),
    ).save(settings.vector_index_path)
    return settings


@asynccontextmanager
async def app_client(settings, *, upstream_status=200):
    calls = []

    async def upstream(request):
        calls.append(json.loads(request.content)["input"])
        await asyncio.sleep(0.01)
        if upstream_status != 200:
            return httpx.Response(upstream_status, json={"detail": "Private upstream error"})
        return httpx.Response(200, json={
            "model": MODEL_ID, "data": [{"index": 0, "embedding": [1.] + [0.] * (DIMENSION - 1)}],
        })

    app = create_app(settings)
    async with app.router.lifespan_context(app), httpx.AsyncClient(
        transport=httpx.MockTransport(upstream)
    ) as provider_client, httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        app.state.retrieval.queries.provider = BharatGenProvider(settings, provider_client)
        yield client, calls


def ids(response):
    assert response.status_code == 200, response.text
    return [row["paper"]["id"] for row in response.json()["results"]]


@pytest.mark.anyio
async def test_hybrid_fuses_filtered_rank_positions(corpus):
    payload = {"query": "robot", "categories": ["cs.RO"], "year_from": 2023, "top_k": 5}
    async with app_client(corpus) as (client, _):
        semantic = ids(await client.post("/api/search", json=payload))
        keyword = ids(await client.post("/api/search", json={**payload, "mode": "keyword"}))
        expected = {
            paper: sum(1 / (61 + ranking.index(paper)) for ranking in (semantic, keyword) if paper in ranking)
            for paper in set(semantic + keyword)
        }
        result = await client.post("/api/search", json={**payload, "mode": "hybrid"})
        assert ids(result) == sorted(expected, key=lambda paper: (-expected[paper], paper))
        assert [row["score"] for row in result.json()["results"]] == pytest.approx(
            [expected[paper] for paper in ids(result)]
        )


@pytest.mark.anyio
async def test_vector_space_rejection_preserves_bm25(corpus):
    previous = Index.load(corpus.vector_index_path)
    replace(previous, embedding_space='{"revision":"different"}').save(corpus.vector_index_path)
    assert Index.load(corpus.vector_index_path).corpus_version == previous.corpus_version
    async with app_client(corpus) as (client, calls):
        assert (await client.post("/api/search", json={"query": "robot"})).status_code == 503
        assert (await client.post("/api/search", json={"query": "robot", "mode": "keyword"})).status_code == 200
        assert not calls


@pytest.mark.anyio
async def test_indexed_distributions_exclude_catalog_only_papers(corpus):
    previous = Index.load(corpus.vector_index_path)
    replace(previous, paper_ids=previous.paper_ids[:3], vectors=previous.vectors[:3],
            input_hashes=previous.input_hashes[:3], indexed_at=previous.indexed_at[:3]).save(corpus.vector_index_path)
    async with app_client(corpus) as (client, _):
        payload = (await client.get("/api/stats")).json()
        assert (payload["total_papers"], payload["indexed_papers"], payload["offline_inference"]) == (5, 3, False)
        assert payload["indexed_categories"] == [
            {"category": "cs.AI", "paper_count": 1}, {"category": "cs.RO", "paper_count": 2},
        ]
        assert payload["publication_years"] == [
            {"year": 2023, "paper_count": 1}, {"year": 2024, "paper_count": 2},
        ]


def test_fts_bootstrap_from_phase_two_and_tracks_changes(tmp_path):
    path = tmp_path / "phase-two.sqlite3"
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        db.execute("""
            INSERT INTO papers (source, external_id, title, abstract, authors_json,
                primary_category, published_at, original_url)
            VALUES ('fixture', 'first', 'Original title', 'Relevant abstract', '[]',
                'cs.AI', '2024-01-01T00:00:00Z', 'https://example.invalid/1')
        """)
    initialize_database(path)
    initialize_database(path)
    papers = PaperRepository(path)
    assert len(papers.keywords("original", Filters(), "relevance", 10)) == 1
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("UPDATE papers SET title = 'Replacement title'")
    assert not papers.keywords("original", Filters(), "relevance", 10)
    assert len(papers.keywords("replacement", Filters(), "relevance", 10)) == 1
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("DELETE FROM papers")
    assert not papers.keywords("replacement", Filters(), "relevance", 10)


@pytest.mark.anyio
async def test_deterministic_semantic_ranking_cosine_and_unicode(corpus):
    async with app_client(corpus) as (client, calls):
        for query in ("robot learning", "  रोबोट\t सीखना  "):
            response = await client.post("/api/search", json={"query": query, "top_k": 4})
            assert ids(response) == [1, 2, 3, 4]
            result = SearchResult.model_validate(response.json())
            assert [item.score for item in result.results] == [1, 1, pytest.approx(0.8), 0]
            assert result.cache_hit is False
        assert calls == ["robot learning", "रोबोट सीखना"]


@pytest.mark.anyio
@pytest.mark.parametrize(("filters", "expected"), [
    ({"categories": ["cs.RO"]}, [1, 3]),
    ({"year_from": 2024, "year_to": 2024}, [2, 3, 4]),
    ({"categories": ["cs.RO"], "year_from": 2024}, [3]),
    ({"sort": "publication_date"}, [2, 4, 3, 5, 1]),
])
async def test_semantic_filters_and_date_sort(corpus, filters, expected):
    async with app_client(corpus) as (client, _):
        response = await client.post("/api/search", json={"query": "robot", **filters})
        assert ids(response) == expected
        limited = await client.post("/api/search", json={"query": "robot", "top_k": 1, **filters})
        assert ids(limited) == expected[:1]


@pytest.mark.anyio
async def test_keyword_lookup_filters_and_empty_results(corpus):
    async with app_client(corpus) as (client, calls):
        body = {"query": "ROBOT", "mode": "keyword"}
        response = await client.post("/api/search", json=body)
        assert set(ids(response)) == {2, 3}
        assert all(row["score"] > 0 for row in response.json()["results"])
        response = await client.post("/api/search", json={**body, "categories": ["cs.RO"], "year_to": 2024})
        assert ids(response) == [3]
        assert ids(await client.post("/api/search", json={**body, "query": "रोबोट"})) == [2]
        assert ids(await client.post("/api/search", json={**body, "query": "notpresent-zzzz"})) == []
        assert ids(await client.post("/api/search", json={"query": "robot", "year_from": 2025})) == []
        assert calls == []


@pytest.mark.anyio
@pytest.mark.parametrize("params", [
    {"query": " \t\n "}, {"query": "a" * 513}, {"top_k": 0}, {"top_k": 51},
    {"year_from": 2024, "year_to": 2023}, {"categories": ["cs.RO'"]}, {"mode": "mixed"},
])
async def test_invalid_query_parameters(corpus, params):
    async with app_client(corpus) as (client, calls):
        assert (await client.post("/api/search", json={"query": "robot", **params})).status_code == 422
        assert calls == []


@pytest.mark.anyio
async def test_catalog_related_comparison_and_browser_preflight(corpus):
    async with app_client(corpus) as (client, calls):
        stats = (await client.get("/api/stats")).json()
        assert stats["total_papers"] == stats["indexed_papers"] == 5
        assert stats["embedding_dimension"] == DIMENSION
        assert sum(item["paper_count"] for item in (await client.get("/api/categories")).json()) == 5
        page = (await client.get("/api/papers?categories=cs.RO&year_from=2023&limit=1&offset=1")).json()
        assert page["total"] == 2 and [paper["id"] for paper in page["papers"]] == [1]
        assert (await client.get("/api/papers/1")).json()["original_url"] == "https://example.invalid/1"
        assert (await client.get("/api/papers/999")).status_code == 404
        assert (await client.get("/api/papers/0")).status_code == 422
        assert (await client.get("/api/papers/10000000000000000000")).status_code == 422
        assert (await client.get("/api/graph/paper/999")).status_code == 404
        assert (await client.get("/api/papers/999/related")).status_code == 404
        assert ids(await client.get("/api/papers/1/related?min_similarity=0.7")) == [2, 3]
        assert ids(await client.get("/api/papers/1/related?min_similarity=0.7&categories=cs.RO&year_from=2024")) == [3]
        assert calls == []
        comparison = await client.post("/api/search/compare", json={"query": "robot", "top_k": 2})
        assert comparison.status_code == 200
        results = comparison.json()
        assert [results[mode]["mode"] for mode in ("keyword", "semantic")] == ["keyword", "semantic"]
        assert [results[mode]["result_count"] for mode in ("keyword", "semantic")] == [2, 2]
        assert calls == ["robot"]
        response = await client.options("/api/search", headers={
            "Origin": "http://127.0.0.1:3000", "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        })
        assert response.status_code == 200
        assert response.headers["Access-Control-Allow-Origin"] == "http://127.0.0.1:3000"
        paths = (await client.get("/openapi.json")).json()["paths"]
        assert set(paths["/api/graph/search"]["post"]["responses"]) >= {"200", "422", "503"}


@pytest.mark.anyio
async def test_graph_exact_edges_threshold_and_stable_communities(corpus):
    async with app_client(corpus) as (client, calls):
        request = {"query": "robot", "node_count": 5, "min_similarity": 0.7}
        graph = GraphResult.model_validate((await client.post("/api/graph/search", json=request)).json())
        assert len(graph.elements.nodes) == 5
        pairs = [(edge.data.source, edge.data.target) for edge in graph.elements.edges]
        assert pairs == [("1", "2"), ("1", "3"), ("2", "3")]
        assert all(edge.data.weight >= 0.7 and edge.data.relationship == "semantic" for edge in graph.elements.edges)
        assert [group.node_ids for group in graph.communities] == [["1", "2", "3"], ["4"], ["5"]]
        assert [group.id for group in graph.communities] == ["community-1", "community-4", "community-5"]
        repeated = (await client.post("/api/graph/search", json=request)).json()
        assert repeated == graph.model_dump(mode="json")
        response = await client.get("/api/graph/paper/1?node_count=4&min_similarity=0.9")
        assert response.status_code == 200
        neighborhood = response.json()
        assert neighborhood["center_id"] == "1"
        assert [node["data"]["id"] for node in neighborhood["elements"]["nodes"]] == ["1", "2"]
        assert len(neighborhood["elements"]["edges"]) == 1
        assert len((await client.get("/api/graph/paper/1?node_count=1")).json()["elements"]["nodes"]) == 1
        assert calls == ["robot", "robot"]
        assert (await client.get("/api/graph/paper/1?node_count=41")).status_code == 422


@pytest.mark.anyio
async def test_cache_deduplicates_persists_and_recovers_invalid_vector(corpus):
    settings = corpus.model_copy(update={"query_cache_enabled": True})
    async with app_client(settings) as (client, calls):
        responses = await asyncio.gather(*[
            client.post("/api/search", json={"query": query})
            for query in ("रोबोट सीखना", "  रोबोट\tसीखना  ")
        ])
        assert {response.json()["cache_hit"] for response in responses} == {True, False}
        assert calls == ["रोबोट सीखना"]
    assert "रोबोट सीखना".encode() not in corpus.query_cache_path.read_bytes()

    async with app_client(settings, upstream_status=403) as (client, calls):
        assert (await client.post("/api/search", json={"query": "रोबोट सीखना"})).json()["cache_hit"] is True
        assert (await client.post("/api/search", json={"query": "unseen query"})).status_code == 503
        assert calls == ["unseen query"]
    with closing(sqlite3.connect(corpus.query_cache_path)) as db, db:
        assert db.execute("SELECT count(*) FROM query_embeddings").fetchone() == (1,)
        db.execute("UPDATE query_embeddings SET dimension = 123")
    async with app_client(settings) as (client, calls):
        assert (await client.post("/api/search", json={"query": "रोबोट सीखना"})).json()["cache_hit"] is False
        assert calls == ["रोबोट सीखना"]


@pytest.mark.anyio
async def test_upstream_failure_is_sanitized_and_offline_features_still_work(corpus):
    async with app_client(corpus, upstream_status=403) as (client, calls):
        response = await client.post("/api/search", json={"query": "robot"})
        assert response.status_code == 503
        assert response.json() == {"detail": "BharatGen query embedding is unavailable"}
        assert (await client.get("/api/papers")).status_code == 200
        assert (await client.get("/api/papers/1/related")).status_code == 200
        assert (await client.get("/api/graph/paper/1")).status_code == 200
        assert (await client.post("/api/search", json={"query": "robot", "mode": "keyword"})).status_code == 200
        assert calls == ["robot"]
        assert not corpus.query_cache_path.exists()


@pytest.mark.anyio
@pytest.mark.parametrize("corrupt", [False, True])
async def test_missing_or_unreadable_index_preserves_keyword_and_health(corpus, corrupt):
    corpus.vector_index_path.unlink()
    if corrupt:
        corpus.vector_index_path.write_bytes(b"bad index")
    async with app_client(corpus) as (client, calls):
        assert (await client.get("/health")).status_code == 200
        assert (await client.get("/api/stats")).json()["index_available"] is False
        assert (await client.post("/api/search", json={"query": "robot", "mode": "keyword"})).status_code == 200
        assert (await client.post("/api/search", json={"query": "robot"})).status_code == 503
        assert (await client.get("/api/papers/1/related")).status_code == 503
        assert calls == []
