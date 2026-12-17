# Corpus expansion and local research workspace

## Launch

Use two PowerShell terminals from the repository root. With the existing virtual environment, pinned E5-small files, and local index artifacts in place, the backend verifies each candidate corpus before choosing the largest valid snapshot. For a smaller fixed demo use `--stage pilot` or `--stage seed`.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m scripts.phase8_demo
```

```powershell
$env:NEXT_PUBLIC_API_BASE_URL = 'http://127.0.0.1:8007'
npm --prefix frontend run build -- --webpack
npm --prefix frontend run start -- --hostname 127.0.0.1 --port 3007
```

Open [ResearchGraph](http://127.0.0.1:3007). The backend binds to `127.0.0.1:8007`. After setup, local inference, BM25, fusion, graphs, and workspace tools work without Internet access. The external arXiv paper links and further metadata ingestion need connectivity. [First-time model and catalog setup](PHASE7.md#setup-and-resume)

## Workspace walkthrough

- Search in Discover and use **Save paper** on a result or in paper details. **Saved papers** keeps the list and exports one `.bib` file.
- **Copy BibTeX** and **Copy APA** are in paper details. APA-style text is based on the listed author names, publication year, arXiv identifier or link, and preprint status. Journal, pages, and DOI are omitted when absent. When the clipboard is unavailable, the text is selectable in the details panel.
- **Research trails** keeps the last 50 distinct Discover searches, including mode, category, dates, and sort. Select a trail to rerun it, or clear the history.
- Open **Corpus statistics** in Library for indexed paper count, primary categories, publication years, model, dimensions, and offline inference status.

Saved papers and trails use browser-local storage with no authentication. Use the same browser profile and exact origin to keep access after a restart. Clearing site data removes the saved items. Private browsing or disabled storage may limit persistence.

## Resume and review

These commands use the existing full-stage checkpoints. Ingestion keeps a single arXiv connection, a minimum 3.1-second interval, and bounded retries with backoff for transport and 5xx failures. HTTP 429 ends the ingest so a future retry can honor the service limit. Indexing uses only missing or changed inputs. The local launcher can still select the verified pilot while expansion runs. [arXiv API terms](https://info.arxiv.org/help/api/tou.html#rate-limits)

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m scripts.phase7_local ingest --stage full
.\.venv\Scripts\python.exe -m scripts.phase7_local index --stage full
.\.venv\Scripts\python.exe -m scripts.phase7_local verify --stage full
.\.venv\Scripts\python.exe -m scripts.phase7_evaluate --stage full
```

The evaluator blocks external connections and records semantic, BM25, and hybrid top tens. Its blinded top-five review pool is deduplicated by query and canonical arXiv ID. Use `relevance_pool.csv` and `rankings.jsonl` in `backend/data/phase7-local/e5-small/full/evaluation/`. Human relevance fields start blank. Cross-language agreement describes ranking consistency; report retrieval precision only after judgment coverage is complete. [Submission baseline](PHASE5_RESULTS.md)

## Catalog composition

The active corpus contains 10,000 unique arXiv papers with 384-dimensional multilingual E5-small embeddings. It includes 1,250 papers in each primary category (cs.AI, cs.CL, cs.CR, cs.CV, cs.DS, cs.LG, cs.RO, and cs.SE). The sampling plan distributes additions across 2020–2026. Its two largest cohorts include the preserved December 2023 and December 2024 seed papers.

| Publication year | Papers |
| --- | ---: |
| 2020 | 1,296 |
| 2021 | 1,296 |
| 2022 | 1,296 |
| 2023 | 1,792 |
| 2024 | 1,776 |
| 2025 | 1,272 |
| 2026 | 1,272 |

Ingestion resumed at 2,755 metadata rows and completed all 168 quotas. Indexing reused the 2,000 exact pilot checkpoints and generated 8,000 vectors in 984.5 seconds (8.13 vectors per second) without failures. SQLite integrity, foreign keys, model identity, vector dimensions, finiteness, and the vector-to-paper mapping passed. The full SQLite catalog is 48,590,848 bytes and the NPZ is 18,964,100 bytes. Both live in `backend/data/phase7-local/e5-small/full/`. The 1,000- and 2,000-paper stage artifacts and submitted BharatGen artifacts remain separate.

## Demonstration queries

The following were run against the active 10,000-paper corpus. The recorded first matches are useful reference points for the demo.

| Query | Mode | Observed first paper |
| --- | --- | --- |
| How can robots learn manipulation tasks from human demonstrations? | Semantic | [Learning Multi-Step Manipulation Tasks from A Single Human Demonstration](https://arxiv.org/abs/2312.15346) |
| रोबोट मानव प्रदर्शनों से वस्तुओं को संभालने के काम कैसे सीख सकते हैं? | Semantic | [Learning Multi-Step Manipulation Tasks from A Single Human Demonstration](https://arxiv.org/abs/2312.15346) |
| Robots human demonstrations se objects ko handle karne ke tasks kaise seekh sakte hain? | Semantic | [Learning Multi-Step Manipulation Tasks from A Single Human Demonstration](https://arxiv.org/abs/2312.15346) |
| How can continuous integration detect and diagnose flaky tests? | Hybrid | [Predicting Intermittent Job Failure Categories for Diagnosis Using Few-Shot Fine-Tuned Language Models](https://arxiv.org/abs/2601.22264) |
| How do post-quantum signature schemes differ in verification cost and signature size? | BM25 | [Digital signature schemes based on code equivalence and syndrome decoding from restricted errors](https://arxiv.org/abs/2606.31601) |

## Measured results and verification

The offline run produced 126 rankings and a deduplicated review pool of 419 unjudged query–paper pairs covering all 42 queries. For the original 18 wordings, median backend service time was 38.03 ms semantic, 20.01 ms BM25, and 43.08 ms hybrid on this host. Semantic and hybrid returned results for all six queries in each of English, Hindi, and Hinglish. BM25 returned results for the English and Hinglish wordings and no results for the Hindi wordings in this run. The catalog mainly contains English titles and abstracts. For the 18 semantic cross-language pairs, mean overlap was 2.06/5 and 3.89/10. Seven pairs shared their first result. No new Precision@5 score is available because relevance review is pending.

Verification passed 64 backend tests, six frontend tests, Python dependency checks, TypeScript checking, and the Webpack production build. A production browser smoke test on the full corpus blocked external requests and covered multilingual search, the BM25 empty state, hybrid filters, both graph views, saved papers, clipboard citations, BibTeX download, trail replay and clearing, browser restart persistence, and mobile corpus statistics.
