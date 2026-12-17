# Install ResearchGraph V2 from a fresh clone

The Windows x64 release candidate was verified with Python 3.11.9, Node 24.16.0 and npm 11.13.0. Use Python 3.11 with SQLite FTS5 and a current Node LTS supported by Next.js (package minimum 20.9). Linux and macOS commands can substitute `python3.11`, `.venv/bin/python` and `export` for PowerShell syntax. Their package and CPU compatibility still need end-to-end verification. Use CPU inference on the verified Windows configuration. An 8 GB RAM machine is a practical starting point, with 16 GB preferred for building and indexing. Leave several GB free for package caches and staging. Model download and ingestion need connectivity during setup.

Clone the V2 branch once published. Until then, use the supplied local V2 checkout. Git contains source and historical evaluation evidence. It contains no model weights, ready-to-run SQLite corpus, or vector index.

```powershell
git clone --branch independent-v2 --single-branch https://github.com/negiakki/ResearchGraph.git
Set-Location ResearchGraph
npm --prefix frontend ci
Set-Location backend
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-local.txt
.\.venv\Scripts\python.exe -m scripts.phase7_download --model e5-small
```

## Build the lightweight 1,000-paper corpus

Run these commands only in a fresh checkout. These harvest 62 papers per category from 2023 and 63 from 2024, then build the local seed. The two bounded dates and quotas reproduce the sampling procedure. Changes to arXiv availability or revisions can change the exact records. The separate 10,000-paper benchmark used the preserved local snapshot.

```powershell
.\.venv\Scripts\python.exe -m scripts.ingest_arxiv --database data/papers.sqlite3 --per-category 62 --from-date 2023-01-01 --to-date 2023-12-31
.\.venv\Scripts\python.exe -m scripts.ingest_arxiv --database data/papers.sqlite3 --per-category 63 --from-date 2024-01-01 --to-date 2024-12-31
.\.venv\Scripts\python.exe -m scripts.phase7_local prepare
.\.venv\Scripts\python.exe -m scripts.phase7_local index --stage seed
.\.venv\Scripts\python.exe -m scripts.phase7_local verify --stage seed
```

For the expanded corpus, run `scripts.phase7_local ingest`, `index` and `verify` in that order with `--stage pilot`, then repeat with `--stage full`. Use one arXiv ingestion process. Retry temporary failures by running the same command later. Completed quotas and embedding checkpoints are reused. The verified full stage needs a valid seed, pilot, matching model identity and complete paper-to-vector mapping. [Expansion commands](PHASE8.md#resume-and-review)

## Launch and troubleshoot

From `backend`:

```powershell
.\.venv\Scripts\python.exe -m scripts.phase8_demo
```

From the repository root in a second terminal:

```powershell
$env:NEXT_PUBLIC_API_BASE_URL = 'http://127.0.0.1:8007'
npm --prefix frontend run build -- --webpack
npm --prefix frontend run start -- --hostname 127.0.0.1 --port 3007
```

Open [ResearchGraph](http://127.0.0.1:3007). The launcher selects the largest validated stage on loopback, uses bundled local ONNX weights, and needs no `.env` or paid credential. `LOCAL_THREADS` defaults to four. `--stage seed` selects the fast local demo explicitly. The frontend origin and API base must match the launcher ports. Rebuild the frontend after changing `NEXT_PUBLIC_API_BASE_URL`.

- If model files fail verification, run the pinned downloader again to diagnose missing files or a size or checksum mismatch.
- If the launcher reports an incompatible corpus, verify the intended stage against its matching SQLite and NPZ files. Rerun the same indexing command to repair an incomplete stage.
- If the port is occupied, stop your earlier demo process or use `--port` and `--frontend-port`, matching them in the frontend commands.
- If Turbopack workers cannot bind a loopback socket, use the Webpack build above. The verified production build used Webpack.
- If Python reports missing FTS5, install a Python build linked to an FTS5-enabled SQLite library.
- Hindi BM25 can return no hits on English-only lexical terms. Use Semantic or Hybrid for Hindi questions. Local browser storage is tied to the same browser profile and origin.
