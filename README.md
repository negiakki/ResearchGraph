# ResearchGraph

ResearchGraph V2 is a local discovery workstation for 10,000 computer science papers. It helps researchers find papers when their questions use different terminology or languages than the papers themselves. All three retrieval modes, paper graphs, and workspace features run offline after setup.

| Version | Corpus and model | Status |
| --- | --- | --- |
| **V1 · Original hackathon submission** | 1,000 arXiv papers, BharatGen Param 2, 2,048 dimensions | [Submission checkpoint](https://github.com/negiakki/ResearchGraph/tree/fbea08b43087cc417c751ebb64dd9ff3bdb49ae5), locally pinned by `submission-embeddathon`. [Historical evaluation](docs/PHASE5_RESULTS.md) |
| **V2 · Independent development** | 10,000 arXiv papers, multilingual E5-small, 384 dimensions, quantized ONNX CPU inference | Post-submission work on `codex/post-submission-development`. [Release audit and preliminary evaluation](docs/PHASE9.md) |

## Research workflow

- **Discover** supports semantic, BM25 keyword, and hybrid retrieval with primary-category and publication-year filters. The original multilingual evaluation uses English, Hindi and Hinglish.
- **Explore** opens a query landscape or a paper neighbourhood. Weighted cosine links connect objects in the current graph, and NetworkX groups them into communities. Edges record semantic similarity, not citations.
- **Library** browses metadata and shows the searchable corpus distribution, active model, dimension and offline inference status.
- **Saved papers** keeps a browser-local reading list and exports BibTeX. Paper details copy BibTeX or APA-style citations from the available metadata.
- **Research trails** locally retains and reopens Discover searches with their mode and filters. **Benchmark** compares semantic and keyword ranks and timings side by side.

## Architecture

```mermaid
flowchart LR
    A["arXiv Atom API"] --> B["Category and month quotas · canonical IDs"]
    B --> C[("SQLite catalog + FTS5")]
    C --> D["Resumable ONNX document batches"]
    D --> C
    D --> E[("Validated model-specific NPZ index")]
    Q["Next.js workstation"] --> R["FastAPI"]
    R --> M["Local ONNX query vector"]
    E --> S["Filtered cosine rank"]
    M --> S
    C --> K["BM25 lexical rank"]
    S --> F["Reciprocal rank fusion"]
    K --> F
    S --> G["NetworkX semantic graphs"]
    F --> Q
    G --> Q
```

The arXiv client uses a single connection, rate limiting, bounded retries and a response cache. The corpus contains 1,250 papers in each of eight primary CS categories over 2020–2026. The indexer embeds title and abstract text with the E5 `passage:` prefix, uses the `query:` prefix for live search, truncates at 512 tokens, applies masked mean pooling and normalizes vectors to unit length. SQLite checkpoints let indexing resume without recalculating unchanged inputs. The atomic NPZ records the model revision, configuration and paper/input hashes.

Semantic search orders filtered document vectors by cosine similarity. SQLite FTS5 BM25 uses exact token matching across weighted titles and abstracts. Hybrid ranks the union of the top 50 filtered results from each branch, adding `1/(60 + rank)` where a candidate appears. A lexical branch with no matches leaves semantic ranking order intact.

The stack is Python, FastAPI, SQLite FTS5, ONNX Runtime, NumPy, NetworkX, Next.js, React, TypeScript and Cytoscape.js. [Architecture and index compatibility](docs/ARCHITECTURE.md) · [API contract](docs/API_CONTRACT.md)

## Getting started

The verified setup uses Windows x64, Python 3.11 with SQLite FTS5, Node.js 24 LTS and CPU inference. Start with 8 GB RAM, with 16 GB recommended for development and indexing. No GPU or API key is required. A fresh clone needs dependencies, the pinned public model download, metadata ingestion and a matching generated index. The 1,000-paper setup is the quickest route. [Fresh-clone installation, corpus generation and troubleshooting](docs/INSTALL.md)

Once setup is complete, run these in separate PowerShell terminals from the repository root.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m scripts.phase8_demo
```

```powershell
$env:NEXT_PUBLIC_API_BASE_URL = 'http://127.0.0.1:8007'
npm --prefix frontend run build -- --webpack
npm --prefix frontend run start -- --hostname 127.0.0.1 --port 3007
```

Open [the workstation](http://127.0.0.1:3007). The launcher validates and selects the largest available local index. [Five verified demo queries](docs/PHASE8.md#demonstration-queries) · [Three-minute walkthrough](docs/PHASE9.md#three-minute-offline-demo)

## Benchmarks and limitations

The frozen 10,000-paper run measured 42 queries per mode, with median service latency of **39.07 ms semantic**, **35.20 ms BM25** and **49.12 ms hybrid** on the verified host. Semantic and hybrid returned results for all 42. BM25 returned results for 36 and missed the six Hindi wordings because indexed titles and abstracts lack Devanagari tokens. The preliminary three-query English relevance review is AI-assisted and awaits human review. Its top-five statistics quantify only that sample. [Method and comparative results](docs/PHASE9.md#evaluation)

Titles, abstracts and metadata are indexed. The corpus covers Computer Science and keeps the original December cohorts, which skew the 2023 and 2024 totals. Cross-language agreement describes rankings. Human relevance judgments and rank-ten coverage remain future work. Additional roadmap items include multilingual lexical support, greater temporal coverage, and release artifact provenance. Browser saves and trails are tied to the local browser profile and origin.

## Source license and third-party attribution

The original ResearchGraph source code is available under the [MIT License](LICENSE), copyright 2026 Akshat Negi. Third-party software, model weights, and research data retain their own terms. The V2 setup downloads [intfloat multilingual E5-small](https://huggingface.co/intfloat/multilingual-e5-small) under the upstream model's MIT terms, installs [ONNX Runtime](https://github.com/microsoft/onnxruntime/blob/main/LICENSE) and other separately licensed dependencies, and retrieves descriptive metadata under the [arXiv API terms](https://info.arxiv.org/help/api/tou.html). Paper links point back to arXiv. See the [license and attribution details](docs/PHASE9.md#licensing-and-artifacts).

## Historical V1 integration

V1 indexed 496 papers from December 2023 and 504 from December 2024. Its original English semantic Precision@5 was 53.33% on six queries with AI-assisted abstract judgments. V1 and V2 use different corpora and relevance samples.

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
