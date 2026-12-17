# Architecture decisions

| Decision | Reason | Alternatives considered | Trade-offs |
| --- | --- | --- | --- |
| Use a Next.js and FastAPI monorepo | Keep frontend and Python retrieval development in one checkout with an HTTP boundary | Single runtime or separate repositories | Local development uses two servers |
| Use SQLite for metadata and plan NumPy storage for vectors | The initial corpus fits on one machine and supports inspectable storage | Hosted relational/vector databases or an embedded vector extension | Future large corpora may need a different search index |
| Initialize the SQLite schema during FastAPI startup | A fresh checkout can start with a valid schema and repeated launches are safe | Run a separate initialization command or add a migration framework immediately | Future schema changes will need explicit migrations |
| Define a provider protocol now and implement BharatGen after a verified request | Keep the application contract independent of unknown wire behavior | Assume an OpenAI-compatible response or build multiple adapters | Phase 1 has no live embedding calls |
| Fetch health directly from the browser | Exercise the same cross-origin path that the local frontend will use | A Next.js proxy or server-only health request | The browser needs a reachable public backend URL and exact CORS origin configuration |
