# Phase 09 release and freeze

## Verified local installation

The demo and release candidate use 10,000 unique arXiv papers with 1,250 papers in each of eight CS categories. Counts from 2020 through 2026 are 1,296, 1,296, 1,296, 1,792, 1,776, 1,272 and 1,272. The two larger years retain the original December cohorts. The active model is `intfloat/multilingual-e5-small` revision `614241f622f53c4eeff9890bdc4f31cfecc418b3`. It uses the pinned INT8 ONNX export on CPU, four threads, 512 tokens, masked mean pooling, query/passage prefixes and L2-normalized 384-dimensional float32 index vectors. Setup and original arXiv links need network access. Search and graphs were verified with external requests blocked.

Paths are relative to the repository root. Sizes are logical bytes.

| Directory | Files and sizes | Verification |
| --- | --- | --- |
| `backend/data/` | `papers.sqlite3` 11,665,408 · `vector-index.npz` 8,553,850 | Original BharatGen 1,000 × 2,048, SQLite and mapping passed |
| `backend/data/submission-fbea08b/` | `papers.sqlite3` 11,665,408 · `vector-index.npz` 8,553,850 · `manifest.json` 444 | Preserved V1 copy, SQLite and mapping passed |
| `backend/data/phase7-local/e5-small/seed/` | `papers.sqlite3` 5,124,096 · `vector-index.npz` 1,900,100 | 1,000 × 384, checkpoint equality verified |
| `backend/data/phase7-local/e5-small/pilot/` | `papers.sqlite3` 10,002,432 · `vector-index.npz` 3,796,100 | 2,000 × 384, checkpoint equality verified |
| `backend/data/phase7-local/e5-small/full/` | `papers.sqlite3` 48,590,848 · `vector-index.npz` 18,964,100 | 10,000 × 384, checkpoint equality and paper/input hashes verified |
| `backend/data/phase7-models/intfloat/multilingual-e5-small/614241f622f53c4eeff9890bdc4f31cfecc418b3/` | `model_qint8_avx512_vnni.onnx` 118,346,824 · `tokenizer.json` 17,082,730 | Both pinned SHA-256 checks passed |
| `backend/data/phase7-local/e5-small/full/evaluation/` | `rankings.jsonl` 264,930 · `relevance_pool.csv` 626,781 · `summary.json` 1,673 | 126 runs and 419 unique unjudged pairs preserved |
| `evaluation/` | `queries.jsonl` 4,719 · `product_outputs.jsonl` 57,632 · `english_relevance_top5.csv` 44,695 · `english_relevance_top5_completed.csv` 44,725 · `phase6/queries.jsonl` 5,231 | Original queries, outputs and 30 historical judgments preserved, plus 24 held-out queries |
| Configuration | `backend/.env` 135 · `backend/.env.example` 263 · `frontend/.env.example` 89 | Actual backend environment ignored, committed examples contain placeholders, V2 launcher bypasses dotenv |

Checkpoints are SQLite `paper_embeddings` rows. Raw vector BLOBs total 8,192,000 bytes in each V1 SQLite copy and 1,536,000, 3,072,000 and 15,360,000 bytes in local seed, pilot and full. These bytes are already included in the database sizes. Full index corpus version is `4c7cd437da57288d5208706468801bb6cae9b0a23c1c0f4822c5f7983c612c2f`.

The workspace measured **4,088,899,147 logical bytes**, including installed dependencies, experimental models, build caches, and local workspace files. The functional V2 corpus and model files are **202,984,502 bytes**. Adding this machine's installed Python and Node dependencies and its serving build gives **891,903,083 bytes** before the small project source files. That estimate excludes build caches, experimental models, earlier snapshots and the user workspace. Frontend and Python dependency folders include the dev dependencies as installed.

## Evaluation

The fixed comparison reuses 42 query wordings (18 original, 24 held-out), run three ways on the same full snapshot. Success means a completed request with at least one hit. Service time includes query embedding and ranking; retrieval time excludes embedding. Relevance uses a separate, purposive sample of three English needs and 25 distinct title/abstract pairs. Grades were assigned with mode, rank and score hidden in the review input. Earlier demo examples were known, and assessment is AI-assisted with human review pending. The remaining 394 pooled pairs are unjudged. [Rubric and scorer](../evaluation/phase9/README.md)

| Mode | Nonempty / empty runs | Median service / retrieval | P@5, three queries | MRR@5, three queries | Shared top 5 / top 10 | Same top result |
| --- | --- | --- | ---: | ---: | --- | ---: |
| E5-small semantic | 42/42 (100%) / 0 | 39.07 / 33.23 ms | 53.33% | 0.750 | 2.06 / 3.89 | 7/18 |
| BM25 | 36/42 (85.71%) / 6 (14.29%) | 35.20 / 35.20 ms | 60.00% | 1.000 | 1.06 / 2.11 | 1/18 |
| RRF hybrid | 42/42 (100%) / 0 | 49.12 / 43.42 ms | 66.67% | 0.833 | 2.28 / 4.17 | 8/18 |

Agreement values average the number of shared canonical arXiv IDs over 18 language pairs (three pairs for each of six needs). A pair with an empty ranking contributes zero shared results and no first-result match. P@5 uses five slots per judged query and only direct relevance counts. MRR@5 uses the first directly relevant hit. P@10, MRR@10 and nDCG@10 remain pending rank-ten judgments. Three selected queries are insufficient for a general comparison. The original V1 53.33% P@5 came from a 1,000-paper corpus and separate AI-assisted binary judgments. It remains a historical result. [V1 evaluation](PHASE5_RESULTS.md)

All three robotics wordings ranked arXiv 2312.15346 first in semantic search. Keyword and hybrid had five directly relevant top-five hits for the sampled low-resource translation question; semantic included a language-normalization paper whose experiments did not address translation. Flaky-test diagnosis exposed broader CI incident, regression-prioritization, and security results. Among the three sampled lists for that query, only one paper per mode directly addressed flaky-test diagnosis.

### Hindi BM25

The loaded titles and abstracts contain zero papers with Devanagari characters, and SQLite FTS5 reported zero Devanagari vocabulary terms. The six Hindi queries had 10–14 distinct lexical terms each and zero indexed term matches. In the live recheck they each returned ten semantic hits, zero BM25 hits, and ten hybrid hits in the same order as semantic. English and Hinglish can reuse English corpus terms while E5 embeds meaning across languages. The production UI displayed an empty search state and the keyword recovery action worked after an injected semantic 503. Query translation is a possible future lexical improvement.

## Security and release

The audit covered 11 pre-freeze commits and 213 reachable Git blobs, current tracked files, the configured local key by exact match, common token/private-key patterns, sensitive filenames and generated file extensions. It found zero credential matches, sensitive environment files, model weights, database files or indexes. The largest historical tracked blob was the 164,783-byte workstation screenshot. Historical commits have one author/committer email address that is outside GitHub's noreply namespace; the address is omitted here. The owner should confirm consent for the existing Git identity and review the new commit identity before publication. Scholarly names in the existing evaluation are public paper attribution. Pattern-based scanning cannot rule out every concealed or unknown secret.

Live read-only GitHub refs showed `master` at `fbea08b43087cc417c751ebb64dd9ff3bdb49ae5`; the local `submission-embeddathon` tag points there. The development branch had no matching remote ref and the submission alias remained local. The existing GitHub default branch still presents V1. Workspace-only `.agents/`, `.codex/` and `backend/.vscode/` were outside the staged release.

### Licensing and artifacts

- The pinned multilingual E5-small repository marks the model and its bundled ONNX export MIT. Preserve the applicable copyright/license notice when distributing model files. Prefer the verified downloader to mirroring weights. [Pinned model card](https://huggingface.co/intfloat/multilingual-e5-small/tree/614241f622f53c4eeff9890bdc4f31cfecc418b3) · [ONNX Runtime license](https://github.com/microsoft/onnxruntime/blob/main/LICENSE)
- The installed frontend manifests report MIT for Next.js, React, Tailwind, Cytoscape and Zod, ISC for Lucide and OFL-1.1 for Geist. Backend package metadata reports MIT for FastAPI, Pydantic, ONNX Runtime and pytest, BSD-3-Clause for Uvicorn, HTTPX and NetworkX, Apache-2.0 for tokenizers, and BSD-3-Clause with additional bundled notices for NumPy. Preserve distributed dependencies' notices.
- arXiv's API terms place its descriptive metadata, including API abstracts, under CC0. That provision covers metadata; paper PDFs, full text and external assets retain their own terms. The reviewed local pipeline used arXiv titles and abstracts, so the corpus is a candidate for release after source provenance and the artifact notice are checked. Derived E5 vectors come from those inputs. Keep a separate provenance, model revision and licensing notice with any redistribution. This audit leaves both the SQLite and NPZ unpublished, and the V1 BharatGen files stay local pending retention or distribution authorization. [arXiv API terms and metadata scope](https://info.arxiv.org/help/api/tou.html)
- This checkout has no project-level license file. Confirm the project owner's intended source license before making an open-source release. The initial release should contain source, notices, setup and reproducible ingestion instructions. Publish approved binaries separately with SHA-256 and provenance only after review.

After approval, the following commands publish a distinct V2 branch and tag from the frozen development HEAD and prepare a draft. They leave the default V1 branch intact. Review the draft before making it public. These commands have not been run.

```powershell
git switch codex/post-submission-development
git push origin HEAD:refs/heads/v2-independent
git tag -a v2.0.0 -m "ResearchGraph V2 independent edition"
git push origin refs/tags/v2.0.0
gh release create v2.0.0 --repo negiakki/ResearchGraph --verify-tag --draft --title "ResearchGraph V2 independent edition"
```

## Three-minute offline demo

Use the [exact launch commands and five verified queries](PHASE8.md#demonstration-queries). The five rows there record the observed first papers. The three robotic-manipulation wordings demonstrate semantic retrieval across script and code-mixing. The flaky-tests Hybrid query shows a broader CI failure match at rank one and the direct flaky-test diagnosis paper at rank two. The post-quantum signatures keyword query demonstrates lexical matching; the first hit addresses signatures but does not by itself answer the full cost and size comparison.

- **0:00–0:30** Show Library statistics and explain the local model, paper count and English-weighted abstract corpus.
- **0:30–1:20** Run the three robotic-manipulation wordings. Open the top paper, its neighbourhood and the research landscape. Explain that graph edges show similarity.
- **1:20–2:10** Run Hybrid on flaky tests and Keyword on post-quantum signatures. Show a saved paper and copy its citation or export the reading list. Reopen a query from Research trails.
- **2:10–3:00** Contrast Hindi keyword coverage with semantic retrieval. Describe sparse judgments and how future human evaluation and optional multilingual lexical query translation could help.

Final checks passed 64 backend tests, six frontend tests, dependency consistency, TypeScript, the Webpack production build, database/vector verification for all three local stages, and the offline production browser smoke test at 10,000 papers. A separate loopback smoke verified Hindi RRF fallback, related-paper requests, and browser error recovery. [Fresh-clone and launch instructions](INSTALL.md)
