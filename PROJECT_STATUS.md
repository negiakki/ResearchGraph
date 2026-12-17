# Project status

## Overview and current phase

ResearchGraph is a multilingual literature discovery and graph exploration framework for computer science. Phase 3 was verified on December 17, 2026. The backend contract is ready for the Phase 4 frontend.

## Implemented and verified

- FastAPI catalog endpoints for stats, categories, paginated papers and paper details.
- Semantic search using the existing BharatGen paper vectors and live query embeddings. SQLite FTS5 BM25 provides independent keyword search. Both modes support category and year filters, relevance or publication-date ordering and bounded top-K results. The comparison endpoint returns the two rankings and timings separately.
- Related-paper retrieval from stored vectors and search landscape and paper neighbourhood graphs with weighted semantic edges. NetworkX runs weighted greedy modularity per connected component. Community labels use source category counts.
- Optional persistent query cache with whitespace normalization, model and dimension validation, and successful-vector retention only. It is disabled by default and during live verification. Enable it only when organizer permission allows retention.
- Manual evaluation format and metric functions. Relevant paper IDs remain unjudged. The frontend still provides the Phase 1 connectivity page.

## Corpus and provider

- **1,000 unique arXiv papers**, 125 each in cs.AI, cs.LG, cs.CV, cs.CL, cs.RO, cs.CR, cs.DS and cs.SE. The catalog spans publication years 2023–2024. SQLite integrity passed.
- **1,000 indexed, 0 failed, 0 pending.** Phase 3 validated the 2,048-dimensional `param2-embedding` index against the catalog. The NPZ SHA-256 matched the Phase 2 snapshot. Phase 3 builds a separate FTS table within the metadata database.
- Live BharatGen requests succeeded through FastAPI for English and Hindi. Both ranked the same paper first. The Phase 2 standalone cross-language check scored 0.970807 for the related pair and 0.375159 for the unrelated text.

## Verification

- 53 backend tests passed, including Phase 1 and Phase 2 regressions. `pip check`, frontend type checking and the Next.js production build passed.
- Live English and Hindi semantic search took 804.68 ms and 322.41 ms respectively in one check, including 788.08 ms and 314.06 ms for query embedding. Keyword retrieval took 3.21 ms. The category- and year-filtered semantic check returned five papers dated 2024 in cs.LG, newest first. The comparison endpoint returned five results per branch.
- Search landscape returned 24 nodes, 50 semantic edges and 3 communities. Paper neighbourhood returned 24 nodes, 54 edges and 4 communities. Both used a 0.65 threshold.
- In a separate instance with the key disabled, uncached semantic search returned HTTP 503. Keyword search, browsing, related papers and paper neighbourhood each returned HTTP 200. Mocked tests separately cover provider-side errors and cache hits, persistence and validation.
- The local key, SQL databases, arXiv caches and vector index are ignored by Git. [Live timings and smoke results](docs/EVALUATION.md) · [Frontend integration contract](docs/API_CONTRACT.md#frontend-integration)

## Limitations and decisions

The corpus is a demonstration sample. Keyword retrieval depends on shared tokens and does not translate a Hindi query. Graph edges reflect measured cosine similarity. Communities depend on the selected papers, similarity threshold and graph density. Larger groups can split or change labels between views.

Uncached semantic queries require BharatGen access. The supplied competition information lists a 6 PM IST cutoff on December 17, 2026. Users can continue browsing, searching by keyword and exploring stored paper relationships during a provider outage, subject to retention permission for the paper vectors. Refreshing or replacing the local paper index requires an API restart.

## Run locally

From the repository root, start FastAPI after installing the [README requirements](README.md).

```powershell
Set-Location backend
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Open [FastAPI OpenAPI docs](http://127.0.0.1:8000/docs). From a second terminal in `backend/`, run the checks using the current corpus and configured key.

```powershell
.venv/Scripts/python.exe -m scripts.verify_search_api
```

To start the existing Next.js landing page from the repository root, run `npm --prefix frontend run dev -- --hostname 127.0.0.1 --port 3000`.

## Latest Git checkpoint

`phase-3` labels `feat: add research search and semantic graph API`. Run `git log -1 phase-3` to display its hash.

## Next phase

Build the Phase 4 search and paper-detail interface against the documented API. Connect filters, pagination, related results and Cytoscape.js graphs. Add explicit empty and unavailable states for semantic features so users can still select keyword search.
