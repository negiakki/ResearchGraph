# Computer Science corpus audit

Phase 4.1 inspected the existing SQLite catalog in read-only mode. The corpus contains 1,000 arXiv papers. The audit groups dates by the stored arXiv publication timestamp in UTC.

## Coverage

| Publication year | Papers | Publication month | Papers |
| --- | ---: | --- | ---: |
| 2023 | 496 | December 2023 | 496 |
| 2024 | 504 | December 2024 | 504 |

All other months have zero papers. The earliest publication timestamp is **2023-12-06 20:59:27 UTC** and the latest is **2024-12-31 23:22:12 UTC**. Across the two years, **670 papers (67.0%)** are dated December 27–31 and **426 (42.6%)** are dated December 30–31.

| Primary arXiv category | 2023 | 2024 | Total |
| --- | ---: | ---: | ---: |
| cs.AI | 62 | 63 | 125 |
| cs.CL | 62 | 63 | 125 |
| cs.CR | 62 | 63 | 125 |
| cs.CV | 62 | 63 | 125 |
| cs.DS | 62 | 63 | 125 |
| cs.LG | 62 | 63 | 125 |
| cs.RO | 62 | 63 | 125 |
| cs.SE | 62 | 63 | 125 |

## Daily distribution

| December day | 2023 | 2024 | December day | 2023 | 2024 |
| --- | ---: | ---: | --- | ---: | ---: |
| 1 | 0 | 0 | 17 | 1 | 4 |
| 2 | 0 | 0 | 18 | 2 | 2 |
| 3 | 0 | 0 | 19 | 6 | 7 |
| 4 | 0 | 0 | 20 | 17 | 14 |
| 5 | 0 | 0 | 21 | 10 | 6 |
| 6 | 2 | 0 | 22 | 35 | 4 |
| 7 | 4 | 0 | 23 | 27 | 18 |
| 8 | 0 | 0 | 24 | 8 | 17 |
| 9 | 2 | 0 | 25 | 17 | 31 |
| 10 | 2 | 0 | 26 | 23 | 24 |
| 11 | 1 | 0 | 27 | 33 | 41 |
| 12 | 9 | 4 | 28 | 51 | 14 |
| 13 | 2 | 7 | 29 | 78 | 27 |
| 14 | 6 | 6 | 30 | 71 | 110 |
| 15 | 2 | 5 | 31 | 87 | 158 |
| 16 | 0 | 5 | | | |

## Sampling method and limitations

The initial six-paper-per-category pilot and follow-up quota commands used the [arXiv ingestion script](../backend/scripts/ingest_arxiv.py). The follow-up requested up to 62 papers per primary category in the 2023 window and 63 per category in the 2024 window, counting the pilot toward the later quota. The feed sorts by descending submission date. Ingestion takes matching primary-category records until the quota is filled and stores stable, deduplicated arXiv IDs. [Ingestion implementation](../backend/app/services/ingestion/arxiv.py)

The December concentration is a consequence of filling quotas from the newest end of each annual window. Equal category counts come from quotas and should not be used to infer arXiv-wide research prevalence. Other months, primary categories outside the selected eight, and other disciplines have no coverage in this sample. Technical papers about medicine can appear because they belong to a selected Computer Science category. The frozen corpus is useful for exercising the interface, but it has limited temporal and topical coverage for subsequent relevance evaluation.

Phase 4.1 left the paper records and embeddings intact. The 1,000 ordered SQLite vectors and the exported NumPy index matched their pre-change SHA-256 checksums.
