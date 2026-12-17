# ResearchGraph engineering instructions

- Read PROJECT_STATUS.md before beginning any new task. Implement the current phase only and update the status and affected documentation after each phase.
- ResearchGraph helps students discover computer science papers through multilingual semantic search and graph exploration. The architecture may grow to cover other disciplines.
- Use Next.js, TypeScript, Tailwind CSS, Lucide and Cytoscape.js on the frontend. Use FastAPI, Pydantic, SQLite, NumPy, NetworkX and HTTPX on the backend.
- Keep API routing, configuration, persistence and embedding services separate. Add dedicated ingestion, indexing, search, graph and evaluation modules when they have working code.
- BharatGen Param 2 Embedding is the sole model in the hackathon product. Document each model call in README.md. Deterministic ranking, graph processing and keyword retrieval are permitted.
- Read secrets only from backend environment variables or backend/.env. Never commit, log, display or send credentials to the frontend. Keep generated databases and vector indices out of Git.
- Use real source metadata and measured outcomes. Label semantic edges as semantic. Use citation edges only with verified citation metadata. Credit data sources and libraries.
- Keep indexes isolated by model. Record the model identifier, dimensions and paper-ID mapping for every index. Make indexing resumable and skip unchanged inputs.
- Test backend behavior with pytest. Run frontend type checking and a production build. Verify changed flows through their normal entry points and record actual outcomes.
- Before each phase checkpoint, review staged files for secrets and generated outputs. Commit the verified phase with a meaningful subject. Publishing requires product-owner approval.
