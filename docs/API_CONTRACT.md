# API contract

The development base URL is `http://127.0.0.1:8000`. FastAPI exposes interactive documentation at `/docs`, ReDoc at `/redoc`, and the machine-readable OpenAPI schema at `/openapi.json`. No API credentials are needed in the browser.

## Endpoints

| Method and path | Input | Response |
| --- | --- | --- |
| GET `/health` | None | `{"status":"ok","service":"ResearchGraph"}` after successful startup |
| GET `/api/stats` | None | Corpus and index information plus the active model's `graph_min_similarity` |
| GET `/api/categories` | None | Array of `{category, paper_count}` |
| GET `/api/papers` | Query filters, `limit` 1–100 (default 20), `offset` 0–1,000,000 (default 0) | `{papers, total, limit, offset}`, ordered by newest publication date then paper ID |
| GET `/api/papers/{paper_id}` | Positive integer SQLite paper ID | Complete paper metadata |
| POST `/api/search` | JSON query, filters, mode, top-K, sort | Search result envelope |
| POST `/api/search/compare` | Same JSON as search with no `mode` field | `{semantic, keyword}` with two independent result envelopes |
| GET `/api/papers/{paper_id}/related` | Query filters, `top_k` 1–50 (default 10), `min_similarity` −1 to 1 (default 0) | `{paper_id, results, result_count}`; excludes the requested paper |
| POST `/api/graph/search` | JSON query, filters and graph options | Search landscape graph |
| GET `/api/graph/paper/{paper_id}` | Query filters and graph options | Neighbourhood graph, including the requested paper |

Paper metadata contains `id`, `source`, `external_id`, `title`, `abstract`, `authors`, `primary_category`, `additional_categories`, `published_at`, `updated_at`, `original_url`, and `ingested_at`. Dates are serialized as ISO 8601 values and `updated_at` can be null. `original_url` comes from the stored arXiv metadata.

## Filters and ranking

- The optional `categories` array accepts up to 16 primary category codes and matches any of those codes. Use repeated GET parameters like `?categories=cs.LG&categories=cs.AI`.
- Optional `year_from` and `year_to` bound publication years inclusively. Each is limited to 1990–2100. For example, `/api/papers?categories=cs.LG&year_from=2024&year_to=2024&limit=20`.
- Search accepts a query of up to 512 characters that contains more than whitespace. Whitespace is collapsed and trimmed before querying. `mode` defaults to `semantic` and accepts `keyword` or `hybrid`. `top_k` defaults to 10 with bounds 1–50.
- `sort` accepts `relevance` (default) or `publication_date`. Filters apply before the top-K cutoff. Relevance ties use ascending paper ID. Publication date sorts newest first, then uses score and paper ID for ties. Date sort can place a weaker newer match above a stronger older match.
- Results are `{rank, score, paper}`. Semantic and related scores are cosine similarities in [−1, 1]. Keyword scores are sign-adjusted SQLite BM25 values. They use different scales. Neither is a probability.

Example request to `POST /api/search` or `POST /api/search/compare` (omit `mode` for compare).

```json
{
  "query": "Methods for training deep neural networks with limited labeled data.",
  "mode": "semantic",
  "categories": ["cs.LG"],
  "year_from": 2024,
  "year_to": 2024,
  "top_k": 5,
  "sort": "relevance"
}
```

The response envelope contains `query` (normalized for display), `mode`, `results`, `result_count`, `latency_ms`, `retrieval_ms`, `embedding_ms`, and `cache_hit`. Service latency includes query embedding and ranking. Retrieval timing covers local filtering and ranking, including local metadata reads. It excludes the provider call and any cache lookup. Embedding timing is zero on a cache hit. `embedding_ms` and `cache_hit` are null for keyword search or when no filtered semantic candidates require a query embedding. Comparison timings are per branch and exclude JSON serialization and network travel to the browser.

## Graph payload for Cytoscape.js

Both graph modes accept `node_count` (default 24, bounds 1–40) and `min_similarity` (default from `/api/stats`, bounds 0–1). Search uses the highest-scoring filtered papers. Neighbourhood always includes the center and applies category, year and similarity filters to its neighbours.

```json
{
  "query": "Vision-based robot manipulation and grasp planning",
  "categories": ["cs.RO"],
  "node_count": 24,
  "min_similarity": 0.65
}
```

The graph envelope contains `mode` (`search` or `paper`), `center_id` (string paper ID for a neighbourhood, null otherwise), `elements`, `communities`, and `cache_hit`. Pass `elements` directly to Cytoscape.js.

| Array | Fields inside each element |
| --- | --- |
| `elements.nodes` | `data.id` as a string, `data.paper` as complete metadata, `data.community_id`, `data.score` (query or center cosine, null on the center) |
| `elements.edges` | `data.id`, `data.source` and `data.target` as string node IDs, `data.weight` as pairwise cosine, `data.relationship` as `semantic` |
| `communities` | `id`, `label`, `paper_count`, `node_ids`, and `dominant_categories` as category counts |

Edges are undirected semantic links. Isolates can be present. Community labels describe groups in the current graph and can change when the query or threshold changes. The underlying arXiv classification stays in `data.paper.primary_category`.

## Frontend integration

1. Issue `GET /api/stats` and `GET /api/categories` for initial index and filter state. Use `GET /api/papers` to browse without query embeddings.
2. Send JSON to `POST /api/search` with `Content-Type: application/json`. Keep semantic and keyword scoring labels distinct. Show the empty state when `result_count` is zero and use `paper.original_url` for the source link.
3. Send the query and graph controls to `POST /api/graph/search`. Use `GET /api/graph/paper/{paper_id}` when a user chooses a paper neighbourhood. Use `data.paper.id` with the paper and related endpoints. Style `semantic` edges as similarity relationships.
4. On HTTP 503, explain which feature is unavailable. Keyword search is an explicit user choice. Display the source categories apart from graph communities.

Default CORS permits the local Next.js origins `http://localhost:3000` and `http://127.0.0.1:3000`, with GET and JSON POST preflight support.

The Phase 4 workstation uses the complete `paper` already included in search, library and graph responses to open a detail panel. It fetches `GET /api/papers/{paper_id}/related` on demand. The dedicated single-paper endpoint remains available to other clients. Discover requests up to 24 papers and reveals these locally in batches. Library uses actual offset pagination. Explore requests a new graph when a user applies changed graph parameters. Selection, coloring, labels and view controls work on the current response.

The Phase 4.1 warning is a client-side display heuristic. Search API payloads, order and scores stay the same. Community `label` strings now come from representative terms in the graph papers or a unique ID and category fallback. API clients should use the existing community `id` for identity. Graph node `score` is query cosine for search landscapes and centre-paper cosine for neighbourhood neighbours. The centre paper's score is null.

## Error behavior

| HTTP status | Meaning |
| --- | --- |
| 404 | The requested paper ID is absent from the catalog |
| 422 | Invalid JSON, blank query, unsupported enum, parameter outside its bounds, or inverted year range |
| 503 | A semantic operation requires a missing, corrupt or incompatible vector index or a query embedding unavailable from BharatGen |

For 404 and 503 the body is `{"detail":"..."}` with a sanitized message. FastAPI's 422 body contains structured validation details. An empty match set returns HTTP 200. Compare returns 503 when its semantic branch is unavailable. The standalone keyword endpoint remains available. /health reports successful process startup, while /api/stats reports vector index availability. Restart the API to load an atomically replaced paper index.
## Hybrid ranking

`POST /api/search` accepts `mode: "hybrid"`. It combines up to 50 filtered candidates per ranking with `1 / (60 + rank)` for each list containing the paper and uses the internal paper ID to break ties. Publication-date sorting applies after fusion to the candidate union. An unavailable semantic provider returns HTTP 503 for the hybrid request. BM25 remains independently available.

Hybrid scores are RRF scores. Semantic graph edges are document cosine similarities.

`GET /api/stats` also reports `indexed_categories` and `publication_years` for the loaded vector IDs. Each uses `paper_count`. `offline_inference` is true when the local query provider and a compatible index both loaded. The existing `total_papers` and `categories` describe SQLite catalog coverage, including any catalog-only records.
