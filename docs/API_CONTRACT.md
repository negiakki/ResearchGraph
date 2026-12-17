# API contract

Development base URL is `http://127.0.0.1:8000`.

## GET /health

There are no request parameters and no authentication. The route returns HTTP 200 with JSON after successful application startup.

```json
{
  "status": "ok",
  "service": "ResearchGraph"
}
```

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

If the SQLite schema cannot initialize, the app fails startup and the endpoint is unavailable. The route makes no external requests and does not query the database after startup. Other HTTP methods are rejected with HTTP 405. Browsers can read responses from the configured CORS origins, which default to `http://localhost:3000` and `http://127.0.0.1:3000`.

FastAPI serves interactive documentation at `/docs`, ReDoc at `/redoc` and the OpenAPI schema at `/openapi.json`.

Phase 2 ingestion, indexing and smoke retrieval run as local CLI commands. The public HTTP contract is unchanged.
