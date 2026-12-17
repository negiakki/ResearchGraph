import argparse
import asyncio
import json
from time import perf_counter

import httpx
from pydantic import SecretStr

from app.core.config import Settings
from app.main import create_app
from scripts.smoke_retrieval import SMOKE_QUERIES


def report_search(label, response):
    response.raise_for_status()
    result = response.json()
    first = result["results"][0]
    print(json.dumps({
        "check": label, "results": result["result_count"], "latency_ms": result["latency_ms"],
        "retrieval_ms": result["retrieval_ms"], "embedding_ms": result["embedding_ms"],
        "cache_hit": result["cache_hit"], "first_title": first["paper"]["title"],
        "first_url": first["paper"]["original_url"], "first_score": first["score"],
    }, ensure_ascii=False))
    return result


def verify_graph(graph, *, threshold):
    nodes = [node["data"]["id"] for node in graph["elements"]["nodes"]]
    edges = [edge["data"] for edge in graph["elements"]["edges"]]
    pairs = set()
    for edge in edges:
        source, target = edge["source"], edge["target"]
        assert source in nodes and target in nodes and source != target
        assert edge["relationship"] == "semantic" and threshold <= edge["weight"] <= 1
        pair = frozenset((source, target))
        assert pair not in pairs
        pairs.add(pair)
    assignments = [node_id for group in graph["communities"] for node_id in group["node_ids"]]
    assert sorted(assignments) == sorted(nodes)
    return {"nodes": len(nodes), "edges": len(edges), "communities": len(graph["communities"])}


async def run(base_url: str):
    query = SMOKE_QUERIES["English ML"]
    async with httpx.AsyncClient(base_url=base_url, timeout=120) as client:
        stats = (await client.get("/api/stats")).raise_for_status().json()
        assert stats["total_papers"] == stats["indexed_papers"] == 1000
        print(json.dumps({"check": "corpus", **stats}))
        english = report_search("English semantic", await client.post("/api/search", json={"query": query}))
        report_search("Hindi semantic", await client.post("/api/search", json={"query": SMOKE_QUERIES["Hindi ML"]}))
        report_search("keyword", await client.post("/api/search", json={"query": "self-training limited labels", "mode": "keyword"}))
        filtered = report_search("filtered semantic", await client.post("/api/search", json={
            "query": query, "categories": ["cs.LG"], "year_from": 2024, "year_to": 2024,
            "sort": "publication_date", "top_k": 5,
        }))
        dates = [result["paper"]["published_at"] for result in filtered["results"]]
        assert dates == sorted(dates, reverse=True) and all(date.startswith("2024") for date in dates)
        assert all(result["paper"]["primary_category"] == "cs.LG" for result in filtered["results"])
        paper_id = english["results"][0]["paper"]["id"]
        started = perf_counter()
        related = (await client.get(f"/api/papers/{paper_id}/related")).raise_for_status().json()
        assert related["results"] and all(row["paper"]["id"] != paper_id for row in related["results"])
        print(json.dumps({"check": "related", "count": related["result_count"], "http_ms": (perf_counter() - started) * 1000}))
        started = perf_counter()
        graph = (await client.post("/api/graph/search", json={"query": query})).raise_for_status().json()
        print(json.dumps({"check": "search graph", "http_ms": (perf_counter() - started) * 1000,
                          **verify_graph(graph, threshold=0.65)}))
        started = perf_counter()
        graph = (await client.get(f"/api/graph/paper/{paper_id}")).raise_for_status().json()
        assert graph["center_id"] == str(paper_id)
        print(json.dumps({"check": "paper graph", "http_ms": (perf_counter() - started) * 1000,
                          **verify_graph(graph, threshold=0.65)}))
        comparison = (await client.post("/api/search/compare", json={"query": query, "top_k": 5})).raise_for_status().json()
        assert comparison["semantic"]["mode"] == "semantic" and comparison["keyword"]["mode"] == "keyword"
        print(json.dumps({"check": "comparison", **{
            mode: {"count": result["result_count"], "latency_ms": result["latency_ms"]}
            for mode, result in comparison.items()
        }}))

    settings = Settings().model_copy(update={"bharatgen_api_key": SecretStr(""), "query_cache_enabled": False})
    offline = create_app(settings)
    async with offline.router.lifespan_context(offline), httpx.AsyncClient(
        transport=httpx.ASGITransport(app=offline), base_url="http://test",
    ) as client:
        checks = (
            ("POST", "/api/search", {"query": query}, 503),
            ("POST", "/api/search", {"query": query, "mode": "keyword"}, 200),
            ("GET", f"/api/papers/{paper_id}", None, 200),
            ("GET", f"/api/papers/{paper_id}/related", None, 200),
            ("GET", f"/api/graph/paper/{paper_id}", None, 200),
        )
        statuses = []
        for method, path, body, expected in checks:
            response = await client.request(method, path, json=body)
            assert response.status_code == expected
            statuses.append(response.status_code)
        print(json.dumps({"check": "simulated missing provider", "statuses": statuses}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify Phase 3 using a running local FastAPI service")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    asyncio.run(run(parser.parse_args().base_url))
