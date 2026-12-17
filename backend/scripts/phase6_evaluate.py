"""Reproduce the offline held-out BM25 baseline and its blinded review pool."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter

from app.core.config import BACKEND_DIR
from app.db.papers import PaperRepository
from app.models.exploration import CompareRequest

QUERY_FILE = BACKEND_DIR.parent / "evaluation" / "phase6" / "queries.jsonl"
FIELDS = ("query_id", "query", "arxiv_id", "title", "abstract", "relevance", "notes")


def pool_candidates(runs, queries, abstracts, depth=5):
    candidates = {}
    for run in runs:
        for paper in run["results"][:depth]:
            candidates[run["query_id"], paper["arxiv_id"]] = paper
    # Keep ranking and method fields out of the review export, and blind the order.
    for query_id, arxiv_id in sorted(
        candidates, key=lambda key: (key[0], hashlib.sha256(":".join(key).encode()).digest())
    ):
        yield {
            "query_id": query_id,
            "query": queries[query_id],
            "arxiv_id": arxiv_id,
            "title": candidates[query_id, arxiv_id]["title"],
            "abstract": abstracts[arxiv_id],
            "relevance": "",
            "notes": "",
        }


def run(database, output):
    if not database.is_file():
        raise ValueError(f"Development catalog does not exist: {database}")
    corpus_hash = hashlib.sha256(database.read_bytes()).hexdigest()
    papers = PaperRepository(database)
    source = [json.loads(line) for line in QUERY_FILE.read_text(encoding="utf-8").splitlines()]
    queries = {item["id"]: item["query"] for item in source}
    if len(queries) != len(source):
        raise ValueError("Held-out query IDs must be unique")

    runs, abstracts = [], {}
    for query_id, query in queries.items():
        params = CompareRequest(query=query, top_k=10, sort="relevance")
        started = perf_counter()
        ranked = papers.keywords(params.query, params, params.sort, params.top_k)
        elapsed = (perf_counter() - started) * 1000
        results = []
        for rank, (paper, score) in enumerate(ranked, 1):
            abstracts[paper.external_id] = paper.abstract
            results.append({
                "rank": rank, "arxiv_id": paper.external_id, "title": paper.title,
                "url": paper.original_url, "bm25_score": score,
            })
        runs.append({"query_id": query_id, "mode": "keyword", "local_retrieval_ms": round(elapsed, 3),
                     "results": results})

    if hashlib.sha256(database.read_bytes()).hexdigest() != corpus_hash:
        raise ValueError("Development catalog changed while recording rankings")
    pool = list(pool_candidates(runs, queries, abstracts))
    output.mkdir(parents=True, exist_ok=True)
    (output / "bm25_outputs.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in runs), encoding="utf-8"
    )
    with (output / "relevance_pool.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        for row in pool:
            for field in ("query", "title", "abstract"):
                if row[field].lstrip().startswith(("=", "+", "-", "@")):
                    row[field] = "'" + row[field]
            writer.writerow(row)
    return len(runs), len(pool), corpus_hash


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=BACKEND_DIR / "data" / "phase6-development" / "papers.sqlite3")
    parser.add_argument("--output", type=Path, default=BACKEND_DIR / "data" / "phase6-development" / "evaluation")
    args = parser.parse_args()
    count, pool, digest = run(args.database, args.output)
    print(f"Recorded {count} BM25 runs and {pool} unjudged unique query/paper pairs.")
    print(f"Source catalog SHA-256: {digest}")


if __name__ == "__main__":
    main()
