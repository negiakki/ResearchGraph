"""Run the fixed benchmark and held-out queries with outbound sockets blocked."""

import argparse
import csv
import ipaddress
import io
import json
import sys
from itertools import combinations
from statistics import mean, median

from fastapi.testclient import TestClient

from app.core.config import BACKEND_DIR, Settings
from app.core.files import atomic_write
from app.main import create_app
from app.services.embeddings.local import MODELS
from scripts.phase7_local import TOTALS, peak_process_bytes, stage_dir

EVALUATION = BACKEND_DIR.parent / "evaluation"


def local_network_only(event: str, args: tuple) -> None:
    if event not in ("socket.connect", "socket.getaddrinfo"):
        return
    host = args[1][0] if event == "socket.connect" else args[0]
    if host == "localhost":
        return
    try:
        loopback = ipaddress.ip_address(host).is_loopback
    except (TypeError, ValueError):
        loopback = False
    if not loopback:
        raise RuntimeError("Outbound network access is disabled during local evaluation")


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def summarize(outputs, labels):
    semantic = [row for row in outputs if row["set"] == "original" and row["mode"] == "semantic"]
    groups = {}
    coverage = {}
    for row in semantic:
        ids = [hit["id"] for hit in row["results"]]
        groups.setdefault(row["need"], []).append(ids)
        if row["language"] == "en":
            relevance = [labels.get((row["query_id"], paper_id)) for paper_id in ids[:5]]
            positive = relevance.count(1)
            unknown = relevance.count(None)
            coverage[row["query_id"]] = {
                "relevant_judged": positive, "unknown": unknown,
                "precision_at_5_bounds": [positive / 5, (positive + unknown) / 5],
                "precision_at_5": None if unknown or len(relevance) != 5 else positive / 5,
            }
    pairs = [pair for group in groups.values() for pair in combinations(group, 2)]
    summary = {
        "english_top5_original_labels_only": coverage,
        "macro_precision_at_5_bounds_original_labels_only": [
            mean(row["precision_at_5_bounds"][i] for row in coverage.values()) for i in range(2)
        ],
        "semantic_agreement": {
            "mean_top5_overlap": mean(len(set(a[:5]) & set(b[:5])) for a, b in pairs),
            "mean_top10_overlap": mean(len(set(a[:10]) & set(b[:10])) for a, b in pairs),
            "same_top1": sum(bool(a and b and a[0] == b[0]) for a, b in pairs),
            "pair_count": len(pairs),
        },
        "median_service_ms_original": {
            mode: median(row["latency_ms"] for row in outputs if row["set"] == "original" and row["mode"] == mode)
            for mode in ("semantic", "keyword", "hybrid")
        },
        "peak_process_mib": round(peak_process_bytes() / 2**20, 1),
    }
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=MODELS, default="e5-small")
    parser.add_argument("--stage", choices=TOTALS, default="seed")
    args = parser.parse_args()
    base = stage_dir(args.model, args.stage)
    sys.addaudithook(local_network_only)
    fixed = read_jsonl(EVALUATION / "queries.jsonl")
    held_out = read_jsonl(EVALUATION / "phase6" / "queries.jsonl")
    with (EVALUATION / "english_relevance_top5_completed.csv").open(encoding="utf-8-sig", newline="") as file:
        prior = list(csv.DictReader(file))
    labels = {(row["query_id"], row["arxiv_id"]): int(row["relevance"]) for row in prior}

    outputs = []
    pool = {
        (row["query_id"], row["arxiv_id"]): (
            row["query_id"], row["query"], row["arxiv_id"], row["title"], row["abstract"], "",
        )
        for row in prior
    }
    settings = Settings(embedding_backend="local", local_model=args.model, local_data_dir=base, _env_file=None)
    with TestClient(create_app(settings)) as client:
        stats = client.get("/api/stats").json()
        if stats["indexed_papers"] != TOTALS[args.stage]:
            raise RuntimeError("Evaluation requires the complete stage index")
        for name, queries in (("original", fixed), ("held_out", held_out)):
            for row in queries:
                for mode in ("semantic", "keyword", "hybrid"):
                    response = client.post("/api/search", json={"query": row["query"], "mode": mode, "top_k": 10})
                    response.raise_for_status()
                    result = response.json()
                    hits = []
                    for hit in result["results"]:
                        paper = hit["paper"]
                        paper_id = paper["external_id"]
                        hits.append({"id": paper_id, "rank": hit["rank"], "title": paper["title"],
                                     "url": paper["original_url"], "score": hit["score"]})
                        if hit["rank"] <= 5 and (name == "held_out" or row.get("language") == "en"):
                            pool[row["id"], paper_id] = (
                                row["id"], row["query"], paper_id, paper["title"], paper["abstract"], "",
                            )
                    outputs.append({
                        "set": name, "query_id": row["id"], "need": row.get("need"),
                        "language": row.get("language", "en"), "mode": mode, "results": hits,
                        **{key: result[key] for key in ("latency_ms", "retrieval_ms", "embedding_ms")},
                    })

    out = base / "evaluation"
    out.mkdir(exist_ok=True)
    atomic_write(out / "rankings.jsonl", lambda file: file.write(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in outputs).encode("utf-8")
    ))
    sheet = io.StringIO(newline="")
    writer = csv.writer(sheet)
    writer.writerow(("query_id", "query", "arxiv_id", "title", "abstract", "human_relevance"))
    writer.writerows(pool[key] for key in sorted(pool))
    atomic_write(out / "relevance_pool.csv", lambda file: file.write(sheet.getvalue().encode("utf-8-sig")))
    summary = {"model": stats["embedding_model"], "corpus_size": stats["indexed_papers"],
               "rankings": len(outputs), "review_rows": len(pool), **summarize(outputs, labels)}
    payload = json.dumps(summary, indent=2) + "\n"
    atomic_write(out / "summary.json", lambda file: file.write(payload.encode()))
    print(payload, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
