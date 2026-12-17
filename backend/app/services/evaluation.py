from collections.abc import Awaitable, Callable, Iterable, Sequence, Set
from time import perf_counter
from typing import TypeVar

from pydantic import BaseModel, Field

from app.models.exploration import PaperId, QueryFilters

T = TypeVar("T")


class EvaluationQuery(QueryFilters):
    id: str = Field(min_length=1)
    language: str = Field(min_length=1)
    topic: str = Field(min_length=1)
    relevant_paper_ids: set[PaperId] | None = None
    relevance_set_complete: bool = False
    judgment_notes: str | None = None


def _retrieved_at(ranking: Sequence[int], k: int) -> set[int]:
    if k <= 0:
        raise ValueError("k must be positive")
    return set(ranking[:k])


def precision_at_k(ranking: Sequence[int], relevant: Set[int], k: int) -> float:
    return len(_retrieved_at(ranking, k) & relevant) / k


def recall_at_k(
    ranking: Sequence[int], relevant: Set[int], k: int, *, relevance_set_complete: bool,
) -> float | None:
    """Return undefined recall when the relevant set is incomplete or empty."""
    retrieved = _retrieved_at(ranking, k)
    return len(retrieved & relevant) / len(relevant) if relevance_set_complete and relevant else None


def mean_reciprocal_rank(judged_rankings: Iterable[tuple[Sequence[int], Set[int]]]) -> float:
    scores = [
        next((1 / rank for rank, paper_id in enumerate(ranking, 1) if paper_id in relevant), 0.0)
        for ranking, relevant in judged_rankings
    ]
    if not scores:
        raise ValueError("At least one judged query is required")
    return sum(scores) / len(scores)


async def measure_latency(operation: Callable[[], Awaitable[T]]) -> tuple[T, float]:
    started = perf_counter()
    result = await operation()
    return result, (perf_counter() - started) * 1000
