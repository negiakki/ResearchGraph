"""Fixed category/month quotas for an additive post-submission corpus."""

from calendar import monthrange
from collections import Counter
from dataclasses import dataclass
from datetime import date

from app.services.ingestion.arxiv import CATEGORIES

SUBMISSION_SIZE = 1000
STAGE_TOTALS = {"pilot": 2000, "full": 10000}


@dataclass(frozen=True)
class Stratum:
    category: str
    first: date
    last: date
    quota: int


def plan(stage: str) -> list[Stratum]:
    additional_per_category = (STAGE_TOTALS[stage] - SUBMISSION_SIZE) // len(CATEGORIES)
    strata = []
    for index, category in enumerate(CATEGORIES):
        windows = []
        for year in range(2020, 2027):
            # The original corpus already covers December 2023 and 2024.
            # December 2026 was still in progress at the Phase 6 cutoff.
            months = list(range(1, 12 if year in {2023, 2024, 2026} else 13))
            offset = (index * 3 + (year - 2020) * 5) % len(months)
            windows.extend((year, months[(offset + step * 4) % len(months)]) for step in range(3))
        quota, remainder = divmod(additional_per_category, len(windows))
        for position, (year, month) in enumerate(windows):
            strata.append(Stratum(
                category, date(year, month, 1), date(year, month, monthrange(year, month)[1]),
                quota + (position < remainder),
            ))
    return strata


def month_quotas(strata: list[Stratum]) -> dict[tuple[str, str], int]:
    return {(item.category, item.first.strftime("%Y-%m")): item.quota for item in strata}


def year_totals(strata: list[Stratum]) -> dict[int, int]:
    counts: Counter[int] = Counter()
    for item in strata:
        counts[item.first.year] += item.quota
    return dict(sorted(counts.items()))
