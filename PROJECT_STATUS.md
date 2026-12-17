# Project status

## Overview and current phase

ResearchGraph is a multilingual literature discovery and graph exploration framework for computer science. Phase 2 was completed and verified on December 17, 2026.

## Implemented and verified

- Next.js landing page and browser connectivity check, FastAPI health route and development CORS.
- BharatGen provider for single texts and ordered batches, with bounded retries, configurable concurrency and validated numeric responses.
- Rate-limited arXiv metadata ingestion with cached Atom feeds, primary-category quotas, canonical paper IDs and resumable category targets.
- Resumable embedding checkpoints in SQLite and a validated, atomically exported NumPy index. The local retrieval CLI returns five cosine-ranked matches with arXiv links.

## Integration and data

- Real BharatGen requests returned HTTP 200, a list of indexed vectors, a usage object and 2,048 finite values per vector. The initial singles took 0.251–0.912 s and the verified two-input batch took 0.414 s. The probe returned no rate-limit headers. Larger batch sizes, input limits and sustained rate limits remain unknown.
- The cross-language sanity check measured **0.970807** for English–Hindi and **0.375159** for English–unrelated. English and Hindi ML smoke queries shared the top result. Robotics and cybersecurity smoke queries also returned five actual papers each. See [evaluation and result links](docs/EVALUATION.md).
- The initial pilot contained 48 papers. The final SQLite corpus contains **1,000 unique arXiv papers**, 125 each in cs.AI, cs.LG, cs.CV, cs.CL, cs.RO, cs.CR, cs.DS and cs.SE. The Atom publication-date windows contributed 496 papers in 2023 and 504 in 2024.
- **1,000 indexed, 0 failed, 0 pending.** Expansion reused 48 embeddings and generated 952 in 123.1 s at 7.73 vectors/s. The NPZ is 8,553,850 bytes and the SQLite database is 10,792,960 bytes. The artifacts are local and Git-ignored.
- Pending work includes the public search API, filters, keyword baseline, graph exploration and formal multilingual relevance evaluation.

## Verification

- 31 pytest tests passed, including the four Phase 1 tests. External requests in automated tests are mocked. The suite verified malformed responses, retry boundaries, arXiv parsing and deduplication, index validation, persistence, interruption and resume, and cosine ranking. `pip check` passed.
- Frontend type checking and the production build passed. Live Uvicorn returned HTTP 200 with the expected CORS header.
- Real arXiv and BharatGen integrations ran separately from unit tests. Verified SQLite integrity, foreign keys, populated metadata, 1,000 distinct source IDs and 1,000 matching NPZ rows. A CLI rerun reused all 1,000 checkpointed embeddings and generated zero new vectors.
- The BharatGen key loaded from local configuration. `backend/.env`, metadata caches, the database and vector index are excluded from Git.

## Bugs, blockers and decisions

No known Phase 2 implementation blockers. The supplied competition information lists 6 PM IST on December 17, 2026 as the API access cutoff. Live query embedding depends on continuing provider access. Organizer permission is required before distributing generated embeddings.

The corpus uses balanced primary categories and two date windows. It is a demonstration sample. The provider is fixed to the verified model and endpoint, and the indexer stores normalized float32 vectors with the paper ID and input hash. See [architecture decisions](docs/DECISIONS.md) for trade-offs.

## Run locally

After the dependency installation in [README.md](README.md), start the backend from a terminal at the repository root.

```powershell
Set-Location backend
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Start the frontend in a second terminal at the repository root.

```powershell
npm --prefix frontend run dev -- --hostname 127.0.0.1 --port 3000
```

Open [ResearchGraph](http://127.0.0.1:3000).

Resume indexing and run live retrieval from `backend/`.

```powershell
.venv/Scripts/python.exe -m scripts.index_embeddings
.venv/Scripts/python.exe -m scripts.smoke_retrieval
```

See the [README reproduction commands](README.md#ingest-index-and-verify) to build the pilot and expanded corpus.

## Latest Git checkpoint

`phase-2` labels `feat: ingest and index arXiv papers with BharatGen`. Run `git log -1 phase-2` to display its hash.

## Next phase

Expose semantic retrieval through FastAPI, add category and year filters, and implement the deterministic keyword baseline. Use the balanced local corpus for integration tests and plan formal human relevance judgments separately.
