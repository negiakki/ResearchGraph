# ResearchGraph

**Discover Research. Connect Knowledge.**

ResearchGraph is a multilingual scientific literature discovery framework using semantic embeddings and graph-based knowledge exploration. Its dark workstation provides English and Hindi search, an interactive semantic graph, a paginated arXiv library, and a side-by-side retrieval comparison.

## Local setup

Requirements are Python 3.11 or newer and Node.js 20.9 or newer with npm. Run from the repository root in PowerShell.

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
npm --prefix frontend ci
```

Start the backend in one terminal.

```powershell
Set-Location backend
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Start the frontend in another terminal from the repository root.

```powershell
npm --prefix frontend run dev -- --hostname 127.0.0.1 --port 3000
```

Open [ResearchGraph](http://127.0.0.1:3000). The sidebar shows backend connectivity. You can also open the [health endpoint](http://127.0.0.1:8000/health) directly. On macOS and Linux, use `backend/.venv/bin/python` from the root and `.venv/bin/python` from the backend directory.

## Configuration

The web app, health endpoint and arXiv ingestion work without credentials. For embeddings, copy `backend/.env.example` to the Git-ignored `backend/.env` and set `BHARATGEN_API_KEY` privately. Environment variables take precedence. Relative storage paths resolve under `backend/`. Blank storage values use `backend/data/papers.sqlite3` and `backend/data/vector-index.npz`. `CORS_ORIGINS` accepts a JSON array of exact frontend origins.

The BharatGen provider defaults to a 30-second timeout, two concurrent requests and two texts per batch. It verifies the configured endpoint against the supplied official URL before sending credentials. Set `BHARATGEN_BATCH_SIZE=1` for single-text requests.

The frontend uses `NEXT_PUBLIC_API_BASE_URL` from its environment or `frontend/.env.local` and defaults to `http://127.0.0.1:8000`. Copy `frontend/.env.example` for a local override. This setting is public and holds only the API origin. Changing it for a production build requires rebuilding the frontend.

The query embedding cache is disabled by default. If organizers permit retention, set `QUERY_CACHE_ENABLED=true`. The separate local SQLite file defaults to `backend/data/query-cache.sqlite3`. It stores up to 1,000 model-tagged normalized vectors keyed by hash of whitespace-normalized query text. It stores no raw query text. Entries persist until evicted by newer inserts or deleted. Stop the API before removing the cache file.

## Search and graphs

| Route | Workspace |
| --- | --- |
| `/` | Discover with semantic and BM25 search, category and year filters, and paper details |
| `/explore` | Search landscape with node selection, community highlighting and graph controls |
| `/explore?paper=<id>` | Paper neighbourhood from the stored index |
| `/library` | Browse paginated papers with category and year filters |
| `/benchmark` | Compare two ranked lists and their measured latencies |

Graph controls apply node count and similarity threshold explicitly. Zoom, fit, reset, fullscreen, label visibility and coloring are local interactions. The Papers tab provides a keyboard-accessible alternative to the graph canvas. Edges visualize measured semantic similarity. See the [demonstration walkthrough](docs/DEMO.md).

Discover searches the [Computer Science corpus](docs/CORPUS_AUDIT.md). When every returned semantic score is below the provisional **0.60** cosine threshold, Discover keeps the whole result set and shows a low-similarity notice. Set `NEXT_PUBLIC_LOW_SIMILARITY_THRESHOLD` in `frontend/.env.local` to override the threshold with a number from −1 to 1. Restart the frontend after editing the environment and rebuild for production. The threshold is a display heuristic that requires calibration with judged queries. BM25 uses its own score scale.

Open [the API documentation](http://127.0.0.1:8000/docs) after starting Uvicorn. The [frontend integration contract](docs/API_CONTRACT.md#frontend-integration) describes result, filter, Cytoscape.js and error payloads. The API validates the paper index at startup and reuses it until restart. It builds SQLite's FTS5 index automatically from the existing titles and abstracts.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/stats
Invoke-RestMethod http://127.0.0.1:8000/api/search -Method Post -ContentType 'application/json' -Body '{"query":"self-training limited labels","mode":"keyword"}'
```

Uncached queries that require a new semantic vector need working BharatGen access. Discover shows a service error and offers an explicit switch to keyword search. Library stays available. Related papers and paper neighbourhood graphs use the locally retained paper index, subject to retention permission.

To reproduce live Phase 3 checks with the API running and the verified corpus present, run `.venv/Scripts/python.exe -m scripts.verify_search_api` from `backend/`. It performs real query embedding calls and separately tests the same application with the provider key disabled.

## Verification

```powershell
Push-Location backend
.venv/Scripts/python.exe -m pytest
Pop-Location
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

## Ingest, index and verify

Run these commands from the repository root in PowerShell. The live probe uses a synthetic sample and the three sanity-check texts. Ingestion downloads descriptive metadata only. The index and retrieval commands use the local configured paths.

```powershell
Set-Location backend
.venv/Scripts/python.exe -m scripts.probe_bharatgen
.venv/Scripts/python.exe -m scripts.ingest_arxiv
.venv/Scripts/python.exe -m scripts.index_embeddings
.venv/Scripts/python.exe -m scripts.smoke_retrieval
```

The pilot targets six primary-category papers in each of eight CS categories. To reproduce the expanded coverage, run the following commands after the pilot. The arXiv API is live, so subsequent runs can collect a different set of records. Run one ingestion process at a time. The script uses one connection, waits at least 3.1 seconds between requests, and caches Atom responses under `backend/data/arxiv-cache` for 24 hours. Run `scripts.ingest_arxiv --help` for category, date, database, cache and refresh options. [arXiv API terms](https://info.arxiv.org/help/api/tou.html) · [arXiv API manual](https://info.arxiv.org/help/api/user-manual.html)

```powershell
.venv/Scripts/python.exe -m scripts.ingest_arxiv --per-category 62 --from-date 2023-01-01 --to-date 2023-12-31
Start-Sleep -Seconds 4
.venv/Scripts/python.exe -m scripts.ingest_arxiv --per-category 63 --from-date 2024-01-01 --to-date 2024-12-31
.venv/Scripts/python.exe -m scripts.index_embeddings
.venv/Scripts/python.exe -m scripts.smoke_retrieval
```

Run `scripts.index_embeddings` again to resume after interruption or add newly ingested papers. The SQLite checkpoint saves completed vectors and the matching input hashes. A successful export writes a NumPy index with model, dimension and paper-row mapping. Reruns skip unchanged inputs and retry unresolved papers. Model-generated vectors and downloaded metadata are stored locally. Get organizer permission before distributing the embeddings.

## Model calls and credits

BharatGen Param 2 Embedding is the only model. The following pathways call the official HTTPS embeddings endpoint through the provider.

- `scripts.index_embeddings` sends `Title: …\n\nAbstract: …` for new or changed arXiv papers.
- `scripts.smoke_retrieval` sends the four built-in search queries or the text passed to `--query`. Ranking uses local cosine similarity.
- `scripts.probe_bharatgen` sends a sample and the three synthetic cross-language sanity-check texts, then verifies a two-text batch. The probe reports timing and validation results while keeping keys and vectors private.
- `POST /api/search` in semantic mode, `POST /api/search/compare`, and `POST /api/graph/search` send the whitespace-normalized query when a query embedding is needed and no permitted cached vector matches. The live verification script exercises these endpoints. Keyword search, related papers, paper neighbourhood graphs and community detection make no model calls.

The API returned 2,048 finite JSON floating-point values per vector. The two-input batch returned indexed results in input order. Response shape, observed latency, similarity checks and limitations are recorded in [evaluation](docs/EVALUATION.md).

Paper identifiers, titles, abstracts, authors, categories and dates come from arXiv descriptive metadata. Paper links point to the original arXiv records. [arXiv API terms and metadata attribution](https://info.arxiv.org/help/api/tou.html)

ResearchGraph uses Next.js, React, TypeScript, Tailwind CSS, PostCSS, Cytoscape.js, Lucide, Geist and Zod on the frontend. The backend uses Python, FastAPI, Pydantic Settings, Uvicorn, SQLite, HTTPX, pytest, NumPy and NetworkX.

See [project status](PROJECT_STATUS.md), [architecture](docs/ARCHITECTURE.md), [decisions](docs/DECISIONS.md), [API contract](docs/API_CONTRACT.md) and [evaluation plan](docs/EVALUATION.md).
