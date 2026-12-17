# Architecture

## Local inference and index compatibility

The embedding provider protocol accepts one query or a batch of document texts. The configured provider pairs with its own database and NPZ. In local mode the FastAPI lifespan initializes ONNX Runtime from pinned local files and skips the external HTTP client. The indexer checkpoints one vector per paper and text hash in SQLite, then exports an atomic NPZ snapshot.

```mermaid
flowchart LR
    Catalog["Isolated SQLite catalog"] --> Batch["Resumable document batches"]
    Batch --> Model["Local ONNX provider"]
    Model --> Checkpoints["Transactional SQLite vectors"]
    Checkpoints --> Snapshot["Versioned NPZ snapshot"]
    Query["Query with filters"] --> Model
    Query --> BM25["SQLite FTS5 BM25"]
    Model --> Cosine["Cosine ranking"]
    Snapshot --> Cosine
    Cosine --> RRF["Reciprocal rank fusion"]
    BM25 --> RRF
    Cosine --> Graph["Semantic graph"]
```

Version 2 snapshots identify the model, pinned revision, export, dimension, prefixes, tokenizer limit, pooling, normalization, document formatting, and ordered paper/input-hash digest. SQLite checks the same space before resuming a local index. At startup, retrieval checks the configured space and the title/abstract mapping. The original BharatGen version 1 format remains readable on its own provider. Persisted query-vector caching remains confined to the original provider and is opt-in. [Phase 7 workflow](PHASE7.md)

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

Both graph modes compute pairwise cosine among at most 40 selected papers. Each node proposes its three strongest positive neighbours at or above the threshold, using stable paper IDs for ties. The union of proposals becomes weighted, undirected semantic edges. Isolates are retained. Weighted greedy modularity runs per connected component. Isolates become singleton communities. The lowest member paper ID still determines the community identifier. Phase 4.1 labels communities using deterministic title-weighted TF-IDF over graph-local paper titles and abstracts. A multi-paper group needs support from at least two papers for a term. Labels use one or two words and are unique within the graph. If terms are unavailable or already used, the label combines the community ID and dominant primary categories. Graph scope, threshold and corpus composition can change memberships and labels. [NetworkX greedy modularity](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.community.modularity_max.greedy_modularity_communities.html)

## Phase 4 workstation

The Next.js App Router hosts the shared workspace shell. CSS variables define the dark canvas, panels, dividers, focus rings and semantic status colors. Geist provides the UI and metric fonts, with Devanagari system fallbacks. Lucide icons label actions. Desktop uses a persistent sidebar and graph inspector. Mobile uses native dialog navigation and a stacked graph inspector.

`frontend/lib/api.ts` centralizes the public API origin. Zod verifies response structures and graph references before rendering. The request hook aborts superseded requests and ignores completion from canceled requests. Search and landscape context live in a layout-level React provider for the current tab. Paper neighbourhood links use only the paper ID, so saved links can open independently of search state. The frontend stores no embedding vectors or query history.

Paper details reuse metadata already returned in search, graph or Library payloads, then retrieve related papers on demand. The browser-only Cytoscape component is lazy-loaded. It seeds CoSE with positions derived from the stable node ordering supplied by the API. Selection and presentation settings update classes and colors without rerunning layout. A changed graph payload gets a fresh layout. Cytoscape and its resize observer are released on unmount. [Cytoscape.js layouts and API](https://js.cytoscape.org/#layouts)

The backend remains the only service that can call BharatGen. A new semantic search or landscape can fail while keyword search, Library and indexed paper neighbourhoods keep working. Compare requires both retrieval modes. Query vector caching stays disabled by default as in Phase 3.

Phase 4.1 adds a browser-only low-similarity warning using the maximum cosine among the returned papers, including when sorted by date. It does not alter candidates, scores or ranking. Explore sizes landscape nodes relative to the available query cosines, marks the top match by score with a stable paper-ID tie-break, and marks the centre paper independently in a neighbourhood. Edge widths and community highlights use the graph's existing measured relationships. The [corpus audit](CORPUS_AUDIT.md) documents the limits of the current sample.

## Phase 6 isolated corpus preparation

The submitted artifacts, backup pair, and development pair have separate Git-ignored paths. The Phase 6 sampler plans fixed category/month quotas and reuses the arXiv metadata cache and additive SQLite checkpoints. Its insert-only conflict handling keeps existing paper metadata consistent with the original embedding inputs. The existing incremental indexer remains the embedding path when authorized. Validation compares the submitted SQLite rows and all exported vector mappings. [Phase 6 operations and evidence](PHASE6.md)
