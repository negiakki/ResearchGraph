# Architecture

## Phase 1 data flow

```mermaid
flowchart LR
    Browser["Next.js landing page"] -->|"GET /health with browser CORS"| API["FastAPI health route"]
    Config["Process environment and backend/.env"] --> App["FastAPI lifespan"]
    App -->|"Apply schema at startup"| SQLite[("SQLite paper metadata")]
    App -->|"Startup succeeds"| API
```

The browser requests the health endpoint directly. The FastAPI lifespan runs the idempotent schema before serving requests. If initialization fails, startup stops. The health endpoint reports that the app can serve requests after startup.

- `frontend/app` holds the layout and landing page. `frontend/components` owns the browser-side health request and its loading, success and retry states.
- `backend/app/api` contains HTTP routes and response types. `backend/app/core` owns configuration. `backend/app/db` owns schema initialization.
- `backend/app/services/embeddings` defines the asynchronous provider protocol and implements BharatGen requests, validation, checkpoints and local index export.

SQLite stores source-specific paper IDs with a unique source and external-ID pair. The internal integer key links each checkpointed embedding to its paper. Author and additional-category lists are JSON arrays. Ingestion normalizes dates to UTC ISO 8601 text, strips arXiv version suffixes and updates a stable record when a newer version arrives.

## Phase 2 data flow

```mermaid
flowchart LR
    Arxiv["Official arXiv Atom API"] --> Ingest["Ingestion CLI and local feed cache"]
    Ingest --> SQLite[("SQLite papers and embedding checkpoints")]
    SQLite --> Build["Indexing CLI and input hashes"]
    Build <-->|"Title and abstract / ordered vectors"| API["BharatGen Param 2 Embedding"]
    Build --> SQLite
    SQLite --> Export["Atomic NPZ export"]
    Export --> Smoke["Local cosine ranking and catalog join"]
    API -->|"Query vectors"| Smoke
```

The provider rejects invalid response models, row indices, dimensions and non-finite values. It sorts returned entries by their index field. A bounded retry policy handles transport errors, HTTP 429 and 5xx. Authentication and invalid-request errors are not retried. The indexer can isolate an invalid batched input by trying its papers individually.

Each successful window persists paper IDs, indexing timestamps, SHA-256 input hashes and little-endian float32 vectors in SQLite. A single database manifest fixes the model and dimension. The export includes only vectors matching current paper content. It writes an atomic NPZ snapshot with sorted paper IDs, row hashes, index timestamps, model and dimension. Both query and paper vectors are L2-normalized before ranking with a dot product, so the scores are cosine similarities. Retrieval validates the snapshot against the SQLite catalog before using it.

## Phase 3 search and exploration

```mermaid
flowchart LR
    Client --> API["FastAPI catalog, search and graph routes"]
    API --> Catalog[("SQLite metadata and FTS5")]
    API --> Retrieval["In-memory NumPy retrieval"]
    Retrieval --> Index["Validated paper snapshot"]
    Retrieval --> Query["Query embedding service"]
    Query --> B["BharatGen Param 2"]
    Query -. optional .-> Cache[("Local query-cache SQLite")]
    Retrieval --> Graph["NetworkX semantic graph and communities"]
```

At startup the server loads the NPZ once and validates model identity, dimensions, finite unit vectors, paper IDs and input hashes against the catalog. Metadata filters select candidate rows before ranking or limiting. NumPy computes cosine similarity over those rows and uses paper ID to break score ties. A single lifespan-managed HTTP client serves query embeddings. Embedding calls and local retrieval are timed separately. Restart the API to adopt a newly exported paper index.

FTS5 builds a title-and-abstract index on first startup. SQLite triggers keep it aligned with paper inserts, updates and deletes. The Unicode61 tokenizer treats combining marks as token characters. User text is split into quoted literal terms joined with OR. BM25 weights title and abstract hits 2:1. Lexical search has no translation or stemming step and has limited cross-language coverage on an English-dominant corpus. [SQLite FTS5](https://www.sqlite.org/fts5.html)

Optional query caching is off by default. When enabled, the separate SQLite cache stores a model ID, SHA-256 hash of the whitespace-normalized query, vector dimension, normalized float32 vector and insertion time. It validates cached vectors on read. Bounded lock stripes prevent duplicate requests for concurrent cache misses for the same query within a process. The cache holds at most 1,000 successful vectors and can be removed independently of the paper index.

Both graph modes compute pairwise cosine among at most 40 selected papers. Each node proposes its three strongest positive neighbours at or above the threshold, using stable paper IDs for ties. The union of proposals becomes weighted, undirected semantic edges. Isolates are retained. Weighted greedy modularity runs per connected component. Isolates become singleton communities. A community is labeled by its most common source categories, with its lowest paper ID determining the community identifier. Graph scope, threshold and corpus composition can all change the groupings. [NetworkX greedy modularity](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.community.modularity_max.greedy_modularity_communities.html)
