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

## Planned retrieval and graph flow

The smoke CLI embeds queries and returns top-five cosine matches. A public search API, an independent keyword retrieval baseline and relevance judgments are future work.

A deterministic graph service will construct semantic edges over indexed neighbors and label them visibly. NetworkX will support graph processing and Cytoscape.js will handle browser interaction. Paper topics will use metadata or deterministic keywords. Citation edges require reliable source metadata.
