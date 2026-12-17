# ResearchGraph

**Discover Research. Connect Knowledge.**

ResearchGraph is a multilingual workstation for finding and exploring computer science literature. The BharatGen Embeddathon submission is preserved. Post-submission ResearchGraph can also embed and search locally with multilingual E5 and combine semantic and BM25 rankings.

**Local demo.** Start the local ONNX provider with its separate paper catalog and index. Once the public model files are downloaded, search, graphs, Saved papers, and Research trails work offline. [Launch commands and demonstration queries](docs/PHASE8.md) · [Initial model setup](docs/PHASE7.md)

## Problem and approach

Researchers entering an unfamiliar field may describe their question in a different language or vocabulary from the papers they need. A configured embedding provider puts each query and each paper's title and abstract in the same embedding space. ResearchGraph ranks by cosine similarity and uses the stored vectors to show nearby papers and graph communities. SQLite FTS5 provides BM25 retrieval. Hybrid mode uses reciprocal rank fusion.

- **Discover** supports English, Hindi, and exploratory Hinglish queries, search modes, category and year filters, source links, and paper details.
- **Explore** shows a semantic landscape for a query or a neighbourhood centred on a paper, with community highlights and accessible paper navigation.
- **Library** browses the arXiv metadata with pagination and filters.
- **Saved papers** keeps a local reading list, copies BibTeX and APA-style citations from paper details, and downloads one BibTeX file for the list.
- **Research trails** reopens recent Discover queries with their search mode, category, dates, and sort.
- **Benchmark** displays semantic and BM25 rankings and timings side by side. The two scores have separate scales.

![ResearchGraph's search landscape and community inspector, captured during Phase 4 browser verification](docs/images/research-landscape.png)

*Phase 4 browser capture using real results. Treat this screenshot as recorded evidence during a demo.*

## Architecture and stack

```mermaid
flowchart LR
    Browser["Next.js workstation"] --> API["FastAPI"]
    Arxiv["arXiv Atom API"] --> Ingest["Metadata ingestion"]
    Ingest --> DB[("SQLite catalog and FTS5")]
    DB --> Indexer["Paper embedding and checkpoints"]
    Indexer <-->|"Titles and abstracts"| Model["BharatGen Param 2 Embedding"]
    Indexer --> NPZ[("Local NumPy paper index")]
    API --> DB
    API --> NPZ
    API <-->|"Semantic query only"| Model
    API --> Graph["Cosine links and NetworkX communities"]
    Graph --> Browser
```

The interface uses Next.js, React, TypeScript, Tailwind CSS, Geist, Lucide, Zod, and Cytoscape.js. The backend uses Python, FastAPI, Pydantic, Uvicorn, HTTPX, SQLite FTS5, NumPy, and NetworkX. [Architecture details](docs/ARCHITECTURE.md) · [API contract](docs/API_CONTRACT.md)

### BharatGen submission integration

BharatGen Param 2 Embedding (`param2-embedding`) was the sole AI model in the submitted version. The backend sends JSON with `POST https://api-3cf4b59f.bharatgen.com/v1/embeddings` and a server-side bearer credential. A single request accepts one string, such as `{"model":"param2-embedding","input":"How can robots learn from demonstrations?"}`. A two-input batch uses an ordered string array in the same `input` field. The provider checks the model and validates **2,048 finite values per vector**. Batch responses are reordered by returned index. Paper vectors are L2-normalized and stored locally as float32.

| Call | Input and batching |
| --- | --- |
| Corpus indexing, `scripts.index_embeddings` | One `Title: <title>\n\nAbstract: <abstract>` string per new or changed paper. Uses batches of up to two strings by default and sends a lone item as a single string. An invalid batch request can be split into individual calls. |
| Live semantic query, `POST /api/search` | One whitespace-normalized query string when the filtered collection needs an embedding and the optional cache misses. |
| Live comparison, `POST /api/search/compare`, and search landscape, `POST /api/graph/search` | Each uses the same single-query embedding path for its semantic result. Comparison also runs local BM25. |
| Diagnostics and smoke retrieval, `scripts.probe_bharatgen` and `scripts.smoke_retrieval` | The diagnostics send individual sample and multilingual strings plus a two-text batch. Smoke retrieval sends the chosen query as one string, or batches the built-in queries in pairs. The submission preflight used one diagnostic string. |
| Phase 5 evaluation | Each of 18 fixed English, Hindi, and Hinglish queries makes one semantic search through the existing single-query path. BM25 runs locally for the same wording. |

`BHARATGEN_BATCH_SIZE` defaults to 2 and accepts 1 for single-text calls. Default request concurrency is 2. The optional persistent query cache is disabled by default and was disabled throughout Phase 5. Paper browsing, BM25, graph algorithms, and paper neighbourhoods make no model calls.

## Dataset

The sample contains **1,000 arXiv papers** across eight Computer Science primary categories: cs.AI, cs.CL, cs.CR, cs.CV, cs.DS, cs.LG, cs.RO, and cs.SE. Each category has 125 records. All papers date from **December 2023 (496)** or **December 2024 (504)**. Filling each annual quota from the newest papers produced strong temporal bias: **67%** of the corpus is dated December 27–31. Retrieval uses titles, abstracts, and metadata. It does not index full-text PDFs. [Corpus audit and data source](docs/CORPUS_AUDIT.md)

## Run from a fresh clone

Install Python 3.11+ with SQLite FTS5, Node.js 20.9+, and npm. From the repository root in PowerShell:

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
npm --prefix frontend ci
```

Start the backend in one terminal and the frontend in another:

```powershell
# Backend, from the repository root
Set-Location backend
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
# Frontend, from the repository root
npm --prefix frontend run dev -- --hostname 127.0.0.1 --port 3000
```

Open [ResearchGraph](http://127.0.0.1:3000) or [FastAPI docs](http://127.0.0.1:8000/docs). On macOS and Linux, use `.venv/bin/python` in place of the Windows virtual-environment executable and `cd` to change directories. The public API origin defaults to `http://127.0.0.1:8000` and can be set using `frontend/.env.example` as a template.

A fresh clone starts with an empty catalog. Download arXiv metadata without a BharatGen key by running the commands below from `backend/`. The historical windows and quotas are reproducible. arXiv metadata, revisions and API availability can change the exact records.

```powershell
.venv/Scripts/python.exe -m scripts.ingest_arxiv --per-category 62 --from-date 2023-01-01 --to-date 2023-12-31
Start-Sleep -Seconds 4
.venv/Scripts/python.exe -m scripts.ingest_arxiv --per-category 63 --from-date 2024-01-01 --to-date 2024-12-31
```

For the post-submission local demo, follow the Phase 7 setup to embed the catalog without an API key. To reproduce the BharatGen submission where authorized, copy `backend/.env.example` to the ignored `backend/.env` and supply a valid BharatGen key privately. Generate a matching index with `.venv/Scripts/python.exe -m scripts.index_embeddings` from `backend/`, then restart FastAPI. The BharatGen indexer sends titles and abstracts to the provider. An exact reproduction of the submission rankings needs the verified submission catalog and matching vectors. Catalogs, indexes, model files, query caches, and credentials are excluded from Git. [Local setup](docs/PHASE7.md)

| Local data and access | Available features |
| --- | --- |
| Ingested paper catalog | Library, metadata, and BM25 search |
| Catalog plus matching retained paper index | Stored-paper neighbours and neighbourhood graphs |
| Catalog, index, and active BharatGen credential | New semantic queries, search landscapes, and live comparison |
| Phase 7 catalog, matching local index, and matching ONNX model | Offline semantic and hybrid search, graphs, and live comparison |

## Evaluation and demonstration

[Phase 6 offline preparation](docs/PHASE6.md) preserves the submitted checkpoint, records the corpus coverage and ranking diagnosis, and separates development data from the demo. The report includes the stratified pilot plan, provider authorization limitation, and held-out BM25 evaluation instructions.

Phase 5 compares English, Hindi, and Hinglish formulations of six information needs. Overlap and exact first-result agreement describe ranking consistency. Separately, the top five semantic results for each of six English queries scored **53.33% macro Precision@5** (16 relevant results out of 30) under AI-assisted title-and-abstract judgments supplied by the project owner. Paper-level developer review is unconfirmed. No independent expert assessment was conducted. Equivalent BM25 relevance judgments were not collected. [Evaluation data, completed judgments, and scorer](evaluation/) · [Phase 5 ranked results and timings](docs/PHASE5_RESULTS.md) · [2–3 minute demo and outage plan](docs/DEMO.md)

Across 18 cross-language pairs, semantic retrieval shared **3.94 of the top five** and **8.06 of the top ten** on average, with **12/18** matching first results. BM25 shared **0.78** and **1.94** respectively, with **3/18** matching first results. BM25 returned no matches for the six Hindi queries in this English-language sample. Median backend service time was **352 ms semantic** and **21 ms BM25**. These are observations from one live run.

## Limitations and future work

The submission dataset covers a temporally concentrated Computer Science sample. Broad or out-of-domain queries can return weak matches. Discover's BharatGen **0.60** low-similarity warning is provisional, configurable through `NEXT_PUBLIC_LOW_SIMILARITY_THRESHOLD`, and requires calibration against judged queries. Local model thresholds are assessed separately. Cosine is a similarity score. Semantic graph edges represent measured similarity. Communities are graph-local groupings. With the legacy BharatGen provider selected, new semantic queries depend on the external API and BM25 remains available during an outage. [Local threshold observations](docs/PHASE7.md#evaluation-and-thresholds)

The relevance evaluation covers only six English queries and 30 results. Title-and-abstract review can miss details found in full text and can struggle to distinguish closely related tasks, such as machine translation and speech recognition. A larger, independently judged evaluation of both retrieval modes, calibration, broader sampling across months and categories, and verified citation links are future work. [Project status](PROJECT_STATUS.md)
