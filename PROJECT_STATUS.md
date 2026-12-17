# Project status

## Overview and current phase

ResearchGraph is a multilingual literature discovery and graph exploration framework for computer science. Phase 4 was completed and verified on December 17, 2026.

## Implemented

- **Discover (`/`)** supports English and Hindi semantic search, BM25 keyword search, category and year filters, result ordering and local expansion of the returned top 24. Results show abstracts, source links, source categories, measured latency and mode-specific scores.
- **Explore (`/explore`, `/explore?paper=<id>`)** presents search landscapes and paper neighbourhoods using actual API graph responses. Cytoscape supports pan, zoom, node drag, selection, neighbour highlighting, fit, view reset, labels and fullscreen. The inspector includes a keyboard-operable list of graph papers, community focus and full paper details.
- **Library (`/library`)** browses the 1,000-paper arXiv catalog with backend offset pagination, category counts and publication-year filters.
- **Benchmark (`/benchmark`)** displays actual semantic and BM25 rankings, measured times and overlaps. Manual relevance judgments and formal evaluation remain Phase 5 work.
- The shell uses local Geist typography with Devanagari fallbacks, original node-link branding, Lucide controls, a persistent desktop sidebar and a mobile navigation drawer. The typed API client validates payloads, cancels superseded requests and shows actionable error states.

## Integration and data

- **1,000 papers, 1,000 indexed, 0 pending.** The 2,048-dimensional BharatGen index matched its Phase 3 SHA-256. The frontend calls FastAPI only.
- Live browser tests returned actual English and Hindi semantic results, displayed the original abstracts, and opened an arXiv source link. Keyword search, Library, related papers and paper neighbourhoods use the existing backend services.
- Category and year options are derived from the backend. Search-landscape context is kept in the current browser tab so a user can return from a paper graph. The optional persistent query cache is still disabled by default.

## Verification

- 53 backend tests and `pip check` passed. Frontend `npm run typecheck` and `npm run build` passed with Next.js 16.5.3. This project has no frontend lint script.
- Playwright with installed Chrome passed the discovery, graph, Library and English/Hindi Benchmark workflows against the production build with zero browser runtime errors. It also verified the explicit keyword switch against a separate keyless FastAPI instance after HTTP 503, while Library and retained-index paper graphs stayed usable.
- The tested landscape returned 24 nodes, 48 semantic edges and 5 communities. The tested neighbourhood returned 24 nodes, 56 semantic edges and 4 communities. One English Benchmark run returned 8 papers per branch at 448 ms semantic and 23 ms keyword. These are single-run times.
- Checked layout at **1440, 1280, 768 and 390 px** with no horizontal overflow. Inspected real desktop and mobile captures, removed the misplaced desktop menu control, and refined graph sizing and legibility.
- Local captures are in `backend/data/phase4-screenshots/`. [API integration contract](docs/API_CONTRACT.md#frontend-integration) · [Demonstration workflow](docs/DEMO.md)

## Limitations and decisions

Discover shows up to 24 returned results with local expansion. Library has true backend pagination and publication-date ordering. The current controls select one primary category at a time. The graph uses cosine relationships and algorithmic communities whose membership can change with the context and threshold.

Uncached semantic search and new search landscapes need live BharatGen access. Paper browsing and keyword search use SQLite. Related papers and neighbourhoods depend on the retained index and permission to use it. A page reload clears in-memory query and landscape context. Paper neighbourhood links remain usable by ID.

## Run locally

Start FastAPI from a terminal at the repository root.

```powershell
Set-Location backend
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Run the workstation in a second terminal at the repository root.

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev -- --hostname 127.0.0.1 --port 3000
```

Open [ResearchGraph](http://127.0.0.1:3000). Configure a different public FastAPI origin with `NEXT_PUBLIC_API_BASE_URL` in `frontend/.env.local`.

## Latest Git checkpoint

`phase-4` labels `feat: build ResearchGraph discovery workstation`. Run `git log -1 phase-4` to display its hash.

## Next phase

Freeze the evaluation query set, collect human relevance judgments against the existing corpus, and report retrieval quality and timing for the two modes. Use the Phase 4 demo walkthrough as the basis for later submission preparation.
