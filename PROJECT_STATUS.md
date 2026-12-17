# Project status

## Overview and current phase

ResearchGraph is a multilingual literature discovery and graph exploration framework for computer science. Phase 1, the local project foundation, was verified on December 17, 2026. Phase 2 is pending.

## Implemented and verified

- Next.js, TypeScript and Tailwind CSS landing page with ResearchGraph identity and a browser-side backend status check. The status includes loading, online and unavailable states with a retry control.
- FastAPI application factory and `GET /health`. Development CORS allows the documented local frontend origins. Pydantic Settings loads optional `backend/.env` values with process environment overrides.
- SQLite initializes on startup. Paper IDs are unique per source and external ID. The schema includes publication and category indexes.
- The async embedding provider contract defines model identity, single-text embedding and ordered batch embedding. A provider can implement batch operations through individual requests.
- Setup instructions, engineering rules, architecture, decision log, API contract and evaluation plan are checked in with Phase 1.

## Integration and data

- BharatGen is configured with the supplied base URL and `param2-embedding` model ID. Zero embedding requests were made. No API key is needed for Phase 1. Response shape, dimensions, input limits, rate limits and batch availability remain unknown.
- The local SQLite database contains **0 papers** and reports `PRAGMA integrity_check = ok`. arXiv ingestion and vector generation have yet to begin.
- Pending beyond Phase 1 are provider and arXiv integration, embedding indexing, ranked retrieval, keyword baseline, graph and topic exploration, and multilingual evaluation.

## Verification

- Python 3.11.9 and pytest 9.2.0. Four tests passed, covering startup and repeat initialization, duplicate-ID enforcement, both local CORS origins and default settings. `pip check` passed.
- Node.js 24.16.0 and Next.js 16.5.3. `npm run typecheck` and `npm run build` passed. The production server started successfully.
- The live Uvicorn endpoint returned HTTP 200 with the expected JSON and Access-Control-Allow-Origin header. Headless Chrome rendered **Backend connected** from the actual API. Blocking the health request rendered **Backend unavailable**, and restoring the request and clicking **Retry** rendered **Backend connected** again.

## Bugs, blockers and decisions

No known Phase 1 bugs or blockers. On the authoring machine, package installation and live loopback checks required execution outside the restricted sandbox. Phase 2 needs a valid BharatGen key in the local backend environment. The supplied competition information lists a 6 PM IST API cutoff on December 17, 2026. Continued access after that time is unconfirmed.

SQLite startup initialization and direct browser-to-API health checks keep local setup small. See [architecture decisions](docs/DECISIONS.md) for trade-offs.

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

## Latest Git checkpoint

`phase-1` labels the verified foundation commit, `feat: initialize ResearchGraph foundation`. Run `git log -1 phase-1` to display its hash.

## Next phase

Verify one real BharatGen request and record the response shape and vector dimension while access is active. Then implement the BharatGen adapter and ingest a small, deduplicated arXiv pilot corpus before scaling.
