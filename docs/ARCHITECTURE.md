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
- `backend/app/services/embeddings` defines an asynchronous protocol for model identity, single-text embedding and ordered batch embedding. Concrete provider integration is planned for Phase 2.

SQLite stores source-specific paper IDs with a unique source and external-ID pair. The internal integer key can link downstream records. Author and additional-category lists are JSON arrays. Planned ingestion will normalize dates into UTC ISO 8601 text. The schema indexes publication date and primary category.

## Planned retrieval and graph flow

arXiv metadata will be ingested into SQLite and passed to the BharatGen provider separately. An incremental index will persist normalized vectors, the matching paper IDs, model identity and dimension metadata. A query will use the same model as its index. Semantic search will rank using cosine similarity and join hits to paper metadata. An independent deterministic keyword baseline will support evaluation.

A deterministic graph service will construct semantic edges over indexed neighbors and label them visibly. NetworkX will support graph processing and Cytoscape.js will handle browser interaction. Paper topics will use metadata or deterministic keywords. Citation edges require reliable source metadata.
