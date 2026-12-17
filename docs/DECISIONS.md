# Architecture decisions

| Decision | Reason | Alternatives considered | Trade-offs |
| --- | --- | --- | --- |
| Use a Next.js and FastAPI monorepo | Keep frontend and Python retrieval development in one checkout with an HTTP boundary | Single runtime or separate repositories | Local development uses two servers |
| Use SQLite for metadata and plan NumPy storage for vectors | The initial corpus fits on one machine and supports inspectable storage | Hosted relational/vector databases or an embedded vector extension | Future large corpora may need a different search index |
| Initialize the SQLite schema during FastAPI startup | A fresh checkout can start with a valid schema and repeated launches are safe | Run a separate initialization command or add a migration framework immediately | Future schema changes will need explicit migrations |
| Verify BharatGen before implementing the provider | Keep the application contract independent of wire behavior and implement the observed format | Assume an OpenAI-compatible response or build multiple adapters | The concrete provider is restricted to the verified model and endpoint |
| Fetch health directly from the browser | Exercise the same cross-origin path that the local frontend will use | A Next.js proxy or server-only health request | The browser needs a reachable public backend URL and exact CORS origin configuration |
| Keep checkpoints in SQLite and export an immutable NPZ snapshot | Commit progress in small windows and give retrieval a validated, atomically replaced index | Rewrite the entire NPZ after each provider request or add a separate vector service | SQLite and the exported NPZ each hold a copy of the vectors |
| Quota by primary arXiv category and sample two date windows | Give all eight categories representation and cover multiple years | Use a single ranked feed or force the suggested unequal category counts | The corpus still reflects a date-based sample and is not representative of all CS literature |
| Use two-input BharatGen batches at concurrency two | Start with a live-verified request size while limiting concurrent outbound traffic | Use a single request per paper or probe larger payloads during ingestion | Maximum upstream batch size and sustained rate limits remain unknown |
