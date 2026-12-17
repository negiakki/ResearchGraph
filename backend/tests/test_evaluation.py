import asyncio
from pathlib import Path

import pytest

from app.services.evaluation import (
    EvaluationQuery, mean_reciprocal_rank, measure_latency, precision_at_k, recall_at_k,
)


def test_metrics_with_manual_example_judgments():
    assert precision_at_k([4, 2, 3], {2, 3}, 3) == pytest.approx(2 / 3)
    assert recall_at_k([4, 2, 3], {2, 3}, 2, relevance_set_complete=True) == 0.5
    assert recall_at_k([4, 2, 3], {2, 3}, 2, relevance_set_complete=False) is None
    assert recall_at_k([4, 2, 3], set(), 2, relevance_set_complete=True) is None
    assert mean_reciprocal_rank([([4, 2, 3], {2, 3}), ([5], {2})]) == 0.25
    with pytest.raises(ValueError):
        precision_at_k([1], {1}, 0)


def test_evaluation_queries_are_unjudged_and_latency_returns_measured_result():
    path = Path(__file__).resolve().parents[1] / "evaluation" / "queries.jsonl"
    queries = [EvaluationQuery.model_validate_json(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert len({query.id for query in queries}) == len(queries)
    assert all(query.relevant_paper_ids is None for query in queries)
    result, milliseconds = asyncio.run(measure_latency(lambda: asyncio.sleep(0, result="ok")))
    assert result == "ok"
    assert milliseconds >= 0
