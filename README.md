# ResearchGraph

**Discover Research. Connect Knowledge.**

ResearchGraph is a multilingual scientific literature discovery framework using semantic embeddings and graph-based knowledge exploration. The project starts with computer science literature. Phase 1 provides a local landing page, backend health endpoint and empty paper metadata store.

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

Open [ResearchGraph](http://127.0.0.1:3000). The landing page should display **Backend connected**. You can also open the [health endpoint](http://127.0.0.1:8000/health) directly. On macOS and Linux, use `backend/.venv/bin/python` from the root and `.venv/bin/python` from the backend directory.

## Configuration

Defaults work without an environment file. For overrides, copy `backend/.env.example` to `backend/.env`. Environment variables take precedence. Relative storage paths resolve under `backend/`. Blank storage values use `backend/data/papers.sqlite3` and `backend/data/vector-index.npz`. Only the SQLite file is created by the application in Phase 1. `CORS_ORIGINS` accepts a JSON array of exact frontend origins.

The frontend uses `NEXT_PUBLIC_API_BASE_URL` from its environment or `frontend/.env.local` and defaults to `http://127.0.0.1:8000`. This setting is public and holds only the API origin. Changing it for a production build requires rebuilding the frontend.

## Verification

```powershell
Push-Location backend
.venv/Scripts/python.exe -m pytest
Pop-Location
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

## Model calls and credits

Phase 1 makes zero model calls. The hackathon version will use only BharatGen Param 2 Embedding. The live response shape, vector dimensions, input limits, throughput and batch support await verification. arXiv is the planned metadata source. The Phase 1 corpus contains zero papers and there are no measured retrieval results.

ResearchGraph uses Next.js, React, TypeScript, Tailwind CSS and PostCSS for the frontend, and Python, FastAPI, Pydantic Settings, Uvicorn, SQLite, HTTPX and pytest for the backend foundation. NumPy and NetworkX are the selected numerical and graph libraries.

See [project status](PROJECT_STATUS.md), [architecture](docs/ARCHITECTURE.md), [decisions](docs/DECISIONS.md), [API contract](docs/API_CONTRACT.md) and [evaluation plan](docs/EVALUATION.md).
