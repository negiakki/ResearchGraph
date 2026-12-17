"""Score human relevance judgments for the recorded English semantic top fives."""

import argparse
import csv
import json
from pathlib import Path

DIRECTORY = Path(__file__).resolve().parent


def read_jsonl(path):
    with path.open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def expected_ranks():
    english = {row["id"] for row in read_jsonl(DIRECTORY / "queries.jsonl") if row["language"] == "en"}
    expected = {
        (run["query_id"], str(paper["rank"])): paper["arxiv_id"]
        for run in read_jsonl(DIRECTORY / "product_outputs.jsonl")
        if run["query_id"] in english and run["mode"] == "semantic"
        for paper in run["results"][:5]
    }
    if len(english) != 6 or set(expected) != {(query, str(rank)) for query in english for rank in range(1, 6)}:
        raise ValueError("Expected five recorded semantic papers for each of six English queries.")
    return expected


def score(rows, expected):
    judgments = {}
    for row in rows:
        position = row["query_id"], row["rank"]
        if position in judgments or expected.get(position) != row["arxiv_id"]:
            raise ValueError(f"Invalid or duplicate query, rank, or paper ID at {position!r}.")
        relevance = row["relevance"].strip()
        if relevance not in ("", "0", "1"):
            raise ValueError(f"Relevance must be blank, 0, or 1 at {position!r}.")
        judgments[position] = relevance
    if judgments.keys() != expected.keys():
        raise ValueError("Keep all 30 rows of the recorded judgment sheet.")

    results = {}
    for query in sorted({query for query, _ in expected}):
        labels = [judgments[query, str(rank)] for rank in range(1, 6)]
        judged = sum(bool(label) for label in labels)
        results[query] = (judged, labels.count("1") / 5 if judged == 5 else None)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "judgments", nargs="?", type=Path, default=DIRECTORY / "english_relevance_top5.csv"
    )
    args = parser.parse_args()
    try:
        with args.judgments.open(encoding="utf-8-sig", newline="") as source:
            rows = csv.DictReader(source)
            required = {"query_id", "rank", "arxiv_id", "relevance"}
            if not required.issubset(rows.fieldnames or []):
                raise ValueError("Missing query_id, rank, arxiv_id, or relevance CSV column.")
            results = score(rows, expected_ranks())
    except (OSError, ValueError, KeyError, AttributeError) as error:
        parser.error(str(error))

    completed = []
    for query, (judged, value) in results.items():
        if value is None:
            print(f"{query}: pending ({judged}/5 judged)")
        else:
            print(f"{query}: Precision@5 = {value:.2f}")
            completed.append(value)
    if len(completed) == len(results):
        print(f"Macro Precision@5 = {sum(completed) / len(completed):.2f}")
    else:
        print(f"Macro Precision@5 pending ({len(completed)}/{len(results)} complete queries).")


if __name__ == "__main__":
    main()
