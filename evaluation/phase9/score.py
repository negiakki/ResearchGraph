"""Score the documented Phase 09 case studies and summarize the frozen runs."""

import argparse
import csv
import json
from itertools import combinations
from pathlib import Path
from statistics import mean, median


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rankings", type=Path)
    args = parser.parse_args()
    with Path(__file__).with_name("judgments.csv").open(encoding="utf-8", newline="") as file:
        labels = {}
        for row in csv.DictReader(file):
            key = row["query_id"], row["arxiv_id"]
            grade = int(row["grade"])
            if key in labels or grade not in (0, 1, 2):
                raise ValueError(f"Duplicate or invalid grade for {key}")
            labels[key] = grade
    rows = [json.loads(line) for line in args.rankings.read_text(encoding="utf-8").splitlines() if line]
    sample = {query for query, _ in labels}
    summary = {}
    for mode in ("semantic", "keyword", "hybrid"):
        runs = [row for row in rows if row["mode"] == mode]
        fixed = [row for row in runs if row["set"] == "original"]
        cases = {}
        for row in runs:
            query = row["query_id"]
            if query not in sample:
                continue
            grades = [labels.get((query, hit["id"])) for hit in row["results"][:5]]
            if None in grades:
                continue
            cases[query] = {
                "p5": grades.count(2) / 5,
                "rr5": next((1 / rank for rank, grade in enumerate(grades, 1) if grade == 2), 0),
            }
        pairs = [
            (a["results"], b["results"])
            for a, b in combinations(fixed, 2) if a["need"] == b["need"] and a["language"] != b["language"]
        ]
        summary[mode] = {
            "runs": len(runs), "empty": sum(not row["results"] for row in runs),
            "median_service_ms_all": median(row["latency_ms"] for row in runs),
            "median_retrieval_ms_all": median(row["retrieval_ms"] for row in runs),
            "median_service_ms_original": median(row["latency_ms"] for row in fixed),
            "judged_top5_queries": len(cases),
            "precision_at_5": mean(case["p5"] for case in cases.values()) if cases else None,
            "mrr_at_5": mean(case["rr5"] for case in cases.values()) if cases else None,
            "cases": cases,
            "language_pairs": len(pairs),
            "mean_shared_top5": mean(len({x["id"] for x in a[:5]} & {x["id"] for x in b[:5]}) for a, b in pairs),
            "mean_shared_top10": mean(len({x["id"] for x in a[:10]} & {x["id"] for x in b[:10]}) for a, b in pairs),
            "top1_matches": sum(bool(a and b and a[0]["id"] == b[0]["id"]) for a, b in pairs),
        }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
