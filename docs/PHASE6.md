# Phase 6 corpus and retrieval report

## Submitted checkpoint and corpus

The local `submission-embeddathon` tag pins commit `fbea08b43087cc417c751ebb64dd9ff3bdb49ae5`. Phase 6 work is isolated on `codex/post-submission-development`. The verified submitted artifacts remain at their original paths. The SQLite backup API created consistent catalog copies, and both copies passed integrity checks, vector mapping validation, and checksum comparison.

| Role | Git-ignored directory |
| --- | --- |
| Original application data | `backend/data/` |
| Submitted backup | `backend/data/submission-fbea08b/` |
| Development clone and evaluation output | `backend/data/phase6-development/` |

Each clone has `papers.sqlite3`, `vector-index.npz`, and a local checksum manifest. Corpus size was **1,000 before and after**. The development clone reused **1,000 paper embeddings** and generated **zero** new paper embeddings. The index remained **8,553,850 bytes**. No corpus indexing pass ran, so there is no indexing duration to report.

| Publication month | Papers before | Papers after |
| --- | ---: | ---: |
| December 2023 | 496 | 496 |
| December 2024 | 504 | 504 |
| **Total** | **1,000** | **1,000** |

These months are also the respective year totals. Each of cs.AI, cs.CL, cs.CR, cs.CV, cs.DS, cs.LG, cs.RO and cs.SE has 125 papers. See the [submitted corpus audit](CORPUS_AUDIT.md) for the full daily distribution.

## Provider and expansion status

The one Phase 6 probe returned **HTTP 200 in 1,603.7 ms** and the client validated one finite **2,048-dimensional** vector at `data[0].embedding`. No credential or vector was stored in the probe output. BharatGen describes the Techfest key as event-only. The project owner confirmed that post-submission bulk use and local retention of new embeddings have no confirmed authorization. Corpus expansion and held-out semantic calls remain deferred. [BharatGen Embeddathon](https://bharatgen.com/events/embeddathon/)

### Prepared sampling plan

The dry-run allocation uses category and publication calendar only. For each category it rotates through three months per year between January 2020 and November 2026. The existing December 2023 and December 2024 coverage is retained, and additional quota is assigned to other months of those years. The most recent partial month was excluded. Counts increase monotonically within the same 168 category/month windows.

| Stage | Total target | Additional papers | Additional per category |
| --- | ---: | ---: | ---: |
| Pilot | 2,000 | 1,000 | 125 |
| Full | 10,000 | 9,000 | 1,125 |

Pilot additions are 144 in each year 2020–2025 and 136 in 2026. The full plan allocates 1,296 per year in 2020–2023 and 1,272 per year in 2024–2026. This is a calendar-stratified sample. The arXiv feed still orders papers newest-first within each selected month.

Dry-run from `backend/` using the existing Python environment:

```powershell
.venv/Scripts/python.exe -m scripts.phase6_corpus --stage pilot
.venv/Scripts/python.exe -m scripts.phase6_corpus --stage full
```

After organizer authorization for post-submission use and retention, start with the pilot. Run one ingestion process at a time. The reused arXiv client caches Atom pages, waits at least 3.1 seconds between requests in the process, has bounded retries, and stops on a rate limit. Successful SQLite inserts are the metadata checkpoints. Existing canonical IDs are excluded across all windows and duplicate inserts leave existing metadata intact. An undersized stratum stops for inspection. [arXiv API terms](https://info.arxiv.org/help/api/tou.html)

From a dedicated PowerShell session in `backend/`, run these commands **only once authorization is in place**:

```powershell
.venv/Scripts/python.exe -m scripts.phase6_corpus --stage pilot --ingest
if ($LASTEXITCODE -ne 0) { throw 'Metadata pilot did not complete' }
$env:DATABASE_PATH = 'data/phase6-development/papers.sqlite3'
$env:VECTOR_INDEX_PATH = 'data/phase6-development/vector-index.npz'
$env:QUERY_CACHE_ENABLED = 'false'
.venv/Scripts/python.exe -m scripts.index_embeddings
if ($LASTEXITCODE -ne 0) { throw 'Indexing pilot did not complete' }
.venv/Scripts/python.exe -m scripts.phase6_corpus --stage pilot --verify
```

The existing indexer compares input hashes before calling Param 2, retains prior checkpointed embeddings, uses the verified batch size and bounded concurrency, and prints counts, duration and throughput. The validation command checks stage quotas, all submitted metadata and SQLite embedding checkpoints, model and dimensions, index-to-catalog hashes, and every exported vector against the corresponding SQLite bytes. Only a successfully verified pilot records the marker required for `--stage full --ingest`. Use the same isolated paths for the full-stage indexer and then run `--stage full --verify`.

## Retrieval failure diagnosis

The [submitted judgments](../evaluation/english_relevance_top5_completed.csv) give **16/30, or 53.33% Precision@5**. Phase 6 inspected the existing semantic and BM25 top ten plus the full 1,000-paper catalog. The counts below use case-insensitive title/abstract phrase screening. A phrase match is a coverage clue and does not add or replace a relevance judgment.

| Need | Submitted semantic P@5 | Corpus and rank evidence | Diagnosis |
| --- | ---: | --- | --- |
| Low-resource machine translation | 0/5 | Translation screening found three title/abstract phrase matches, zero matching titles, and one that also matched low-resource wording. That paper was Sinhala transliteration at semantic rank 4. The other phrase matches were a domain knowledge platform and a faithfulness survey. The semantic top five also contains ASR, language adaptation, and general language-model work. | Thin direct coverage is the stronger explanation in this sample. Mixing nearby language tasks is visible, but the screening did not identify a clear unranked direct translation candidate. |
| Image object detection | 2/5 | Thirteen titles or abstracts matched detection terminology, six in titles. The top two semantic hits address classification. [B2Net](https://arxiv.org/abs/2501.00426) directly proposes an object detector and was ranked ninth. [MARS](https://arxiv.org/abs/2312.15275) targets underwater object detection and was outside the recorded semantic top ten. | A ranking problem is observable: directly targeted detector work exists below the cutoff. Narrow domain coverage also remains plausible. |
| Phishing email and malicious link detection | 3/5 | All four title/abstract matches for phishing, smishing, or malicious URLs occupied semantic ranks 1–4. The SMS-focused rank 1 was judged irrelevant to the submitted need. The three originally judged relevant results occupied ranks 2–4. | Thin direct coverage limits the evidence for improving the cutoff. Ranking also favoured an adjacent channel at rank 1. No additional directly relevant paper outside the cutoff was independently established. |

Translation terms were `machine translation`, `neural translation`, `translation system`, and `automatic translation`, with a secondary low-resource wording check. Detection used object detection, object detector variants, and object bounding or boundary box terms. The scan can miss alternate phrasing and does not estimate recall. The previous BM25 results have no matching relevance judgments, and the submitted numbers and labels are preserved.

## Held-out evaluation

The [24 held-out queries](../evaluation/phase6/queries.jsonl) cover three new English information needs in each of eight CS areas. The previous 18 English, Hindi, and Hinglish formulations remain the fixed submitted evaluation. Running the existing BM25 path against the local development clone produced 24 actual result lists, 240 ranked rows, and 120 deduplicated query/paper review pairs at depth five. Median local retrieval was **5.79 ms** on this single run. This timing excludes transport and is separate from the submitted latency measurements.

The rankings are in `backend/data/phase6-development/evaluation/bm25_outputs.jsonl`. The review file `relevance_pool.csv` in the same directory contains real titles and abstracts in stable blinded order with empty relevance and notes columns. The pool currently contains one ranking method. Rebuild it with both methods when authorized semantic results become available. It supports a review workflow but does not yet provide held-out accuracy or cross-language agreement.

Regenerate only the local BM25 evidence with `.venv/Scripts/python.exe -m scripts.phase6_evaluate` from `backend/`. This runs without an embedding provider. The frozen query set and generator are tracked, while evaluation exports and both corpus copies stay outside Git.

## Verification

The backend suite passed 60 tests, including additive deduplication, sampling quota monotonicity, blinded pool deduplication, and exact SQLite-to-index vector verification. The three existing frontend tests, TypeScript checking, production build, and Python dependency consistency checks passed. No layout, endpoint contract, submitted evaluation, paper, or vector changed.
