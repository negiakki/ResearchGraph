# Phase 7 local ResearchGraph

## Offline demo on this checkout

The original submission is pinned by `submission-embeddathon` at `fbea08b43087cc417c751ebb64dd9ff3bdb49ae5`. This development branch serves the selected local model only when requested through `EMBEDDING_BACKEND=local`.

Run from the repository root in two PowerShell terminals. These ports leave the earlier demo undisturbed.

```powershell
Set-Location backend
$env:EMBEDDING_BACKEND = 'local'
$env:LOCAL_MODEL = 'e5-small'
$env:LOCAL_DATA_DIR = 'data/phase7-local/e5-small/seed'
$env:HF_HUB_OFFLINE = '1'
$env:CORS_ORIGINS = '["http://127.0.0.1:3007"]'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8007
```

```powershell
$env:NEXT_PUBLIC_API_BASE_URL = 'http://127.0.0.1:8007'
npm --prefix frontend run build -- --webpack
npm --prefix frontend run start -- --hostname 127.0.0.1 --port 3007
```

Open [the local workstation](http://127.0.0.1:3007). Try an English question, its Hindi or Hinglish variant, Hybrid mode, and the research landscape. Open a paper and switch to its neighbourhood. The sidebar reports the active model and indexed count. Paper source links require network access.

## Setup and resume

Use the repository's regular Python and Node setup, then install the optional local runtime and fetch the pinned public files. Fresh setup needs network access and a local source SQLite catalog with the original 1,000 paper metadata rows under `backend/data/papers.sqlite3`. `prepare` copies only metadata into the new corpus, preserves IDs and rebuilds FTS. Local search needs the model files, that stage's SQLite catalog, and its matching NPZ.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-local.txt
.\.venv\Scripts\python.exe -m scripts.phase7_download --model e5-small
.\.venv\Scripts\python.exe -m scripts.phase7_local prepare
.\.venv\Scripts\python.exe -m scripts.phase7_local benchmark
.\.venv\Scripts\python.exe -m scripts.phase7_local index
.\.venv\Scripts\python.exe -m scripts.phase7_local verify
.\.venv\Scripts\python.exe -m scripts.phase7_evaluate
```

Run expansion from `backend`. Each stage validates its predecessor and starts with a separate SQLite copy of its verified checkpoints. Rerun the interrupted command to resume. Keep one ingestion process active to respect arXiv's service limits. After validation, set `LOCAL_DATA_DIR` to the chosen stage before restarting the backend.

```powershell
.\.venv\Scripts\python.exe -m scripts.phase7_local ingest --stage pilot
.\.venv\Scripts\python.exe -m scripts.phase7_local index --stage pilot
.\.venv\Scripts\python.exe -m scripts.phase7_local verify --stage pilot
.\.venv\Scripts\python.exe -m scripts.phase7_evaluate --stage pilot
.\.venv\Scripts\python.exe -m scripts.phase7_local ingest --stage full
.\.venv\Scripts\python.exe -m scripts.phase7_local index --stage full
.\.venv\Scripts\python.exe -m scripts.phase7_local verify --stage full
.\.venv\Scripts\python.exe -m scripts.phase7_evaluate --stage full
```

The plan uses the existing eight primary CS categories and samples rotated publication months in 2020–2026. It keeps the December 2023 and December 2024 baseline and fills the additional monthly quotas from the latest eligible arXiv records in each selected month. This improves calendar coverage while retaining a within-month recency preference. Metadata is deduplicated by canonical arXiv identifier. The client uses one connection, at least 3.1 seconds between request starts, bounded backoff, and stops on HTTP 429. [arXiv API terms](https://info.arxiv.org/help/api/tou.html)

## Hardware and model selection

The host has an AMD Ryzen 7 5800HS with 8 physical and 16 logical cores, 15.4 GiB of visible RAM with 1.8 GiB available during inspection, and about 179 GiB free disk. The NVIDIA RTX 2050 reported 4,096 MiB VRAM with 3,770 MiB free on the sampled run. Driver 566.07 advertises CUDA 12.7 compatibility. The installed ONNX Runtime runs this demo on the CPU; CUDA inference was not tested.

The selected demo configuration is quantized multilingual E5-small, four CPU inference threads, and batches of eight documents. E5 uses `query: ` and `passage: ` prefixes for all languages, a 512-token limit, masked mean pooling, and L2 normalization. BGE-M3 uses dense CLS pooling and L2 normalization without prefixes. Its documented native limit is 8,192 tokens; the comparison setup caps it at 512 for this title-and-abstract workload.

| Candidate | License | Dimensions | Pinned ONNX weights | Model card |
| --- | --- | ---: | ---: | --- |
| multilingual-e5-small | MIT | 384 | 118,346,824 B INT8 | [intfloat](https://huggingface.co/intfloat/multilingual-e5-small) |
| multilingual-e5-base | MIT | 768 | 278,686,411 B INT8 | [intfloat](https://huggingface.co/intfloat/multilingual-e5-base) |
| bge-m3 dense | MIT | 1,024 | 2,267,611,083 B graph and tensor files | [BAAI](https://huggingface.co/BAAI/bge-m3) |

The 128-paper benchmark draws 16 papers per category. E5-small encoded the sample in **16.27 s (7.87 papers/s)** with a **929.6 MiB** peak process working set, **3.91 ms** median query encoding, and **2.89 of 5** average top-five cross-language overlap on the sample. The seed indexing run produced **1,000 new vectors in 118.7 s**, about **8.43 papers/s**, with zero failed papers. Model and tokenizer files total **135,429,554 bytes**.

On the same sample and CPU settings, E5-base took **39.48 s (3.24 papers/s)**, used **894.9 MiB** peak working set, and returned **11.05 ms** median query encoding and **2.44 of 5** average top-five overlap. The small model was faster at both batch and query inference, uses a smaller download, and had higher ranking agreement on this unjudged sample. The two peak memory observations reflect individual process runs.

BGE-M3 completed the same sample in **121.94 s (1.05 papers/s)** with three CPU threads and batches of two. It used **1,601.6 MiB** peak process working set and recorded **54.04 ms** median query encoding and **3.72 of 5** average top-five overlap. BGE-M3 had the highest sample agreement. E5-small was selected for the demo because its measured throughput, query latency, and storage fit the local workload; ranking agreement alone cannot establish relevance. The verified model and tokenizer files for all three candidates occupy **2,715,892,529 bytes**. Only E5-small was indexed beyond the candidate sample.

## Evaluation and thresholds

The offline harness blocks non-loopback Python socket connections and exercises the actual FastAPI search routes. These overlap and first-result figures measure ranking consistency. This is a single-machine run per corpus. The historical semantic latency included upstream transport. [Original results](PHASE5_RESULTS.md)

| Corpus and model | Mean shared top 5 | Mean shared top 10 | Exact top result | Median semantic / BM25 / RRF | Peak evaluation memory |
| --- | ---: | ---: | ---: | --- | ---: |
| 1,000, submitted BharatGen | 3.94 | 8.06 | 12/18 | 351.92 / 21.00 / — ms | — |
| 1,000, E5-small | 2.33 | 4.44 | 13/18 | 8.44 / 4.27 / 9.70 ms | 562.3 MiB |
| 2,000, E5-small | 1.89 | 4.17 | 11/18 | 10.75 / 4.99 / 11.87 ms | 562.6 MiB |

Only 12 of 30 E5-small English semantic top-five pairs were previously judged on the seed. Nine were relevant, three nonrelevant, and 18 are unjudged. On the pilot, seven were previously judged relevant, three nonrelevant, and 20 are unjudged. The resulting 30%–90% seed and 23.33%–90% pilot Precision@5 bounds reflect label coverage only. Full Precision@5 requires completing the review sheet. The recorded BharatGen **53.33%** uses the original AI-assisted abstract judgments. The local harness writes 126 actual runs per stage across the original 18 wordings and held-out 24 English queries. The blinded review pool deduplicates by query and arXiv ID and includes the original English top fives. The seed pool contains 312 rows and the pilot pool contains 315 rows.

The old BharatGen 0.60 query warning remains restricted to that provider. On the E5-small seed, an out-of-domain cardiovascular query scored 0.848 for its first hit, close to representative in-domain scores. The local demo leaves this warning disabled pending judged calibration. The provisional E5-small graph cutoff is **0.86**. On eight held-out landscapes it yielded a median 48.5 edges over 24 nodes, compared with 52.5 at 0.65. The graph remains adjustable, and edge weights describe semantic similarity.

## Existing local artifacts

Paths are relative to this checkout. The original and both previously created copies were inspected read-only. Each has 1,000 vectors with 2,048 dimensions. SQLite integrity, exact checkpoint/vector equality, and paper ID/text mappings passed. The NPZ SHA-256 remained `58f09336a2b10493a9001b20c9d460e37c9f58ef653eede05cba451b047806af`. No further BharatGen request or backup copy of its vectors was made.

| Directory | SQLite `papers.sqlite3` | NPZ `vector-index.npz` | Checkpoint or manifest |
| --- | ---: | ---: | --- |
| `backend/data/` | 11,665,408 B | 8,553,850 B | SQLite `paper_embeddings` and `embedding_index_config` |
| `backend/data/submission-fbea08b/` | 11,665,408 B | 8,553,850 B | `manifest.json`, 444 B |
| `backend/data/phase6-development/` | 11,665,408 B | 8,553,850 B | `manifest.json`, 445 B |
| `backend/data/phase7-local/e5-small/seed/` | 5,124,096 B | 1,900,100 B | SQLite local space and 1,000 checkpoints |
| `backend/data/phase7-local/e5-small/pilot/` | 10,002,432 B | 3,796,100 B | SQLite local space and 2,000 checkpoints |
| `backend/data/phase7-local/e5-small/full/` | 12,034,048 B | Pending | 2,755 metadata rows and 2,000 reused local checkpoints |

The seed covers the unchanged 496 December 2023 and 504 December 2024 papers, with 125 papers per category. The pilot reused the 1,000 local seed vectors and finished 1,000 more in **112.0 seconds**, with zero failed papers. All eight categories contain 250 papers each.

| Pilot year | Total | Monthly counts from January to December |
| --- | ---: | --- |
| 2020 | 144 | 12 in each month |
| 2021 | 144 | 12 in each month |
| 2022 | 144 | 12 in each month |
| 2023 | 640 | 18, 12, 12, 12, 18, 12, 6, 18, 18, 6, 12, 496 |
| 2024 | 648 | 6, 18, 18, 6, 12, 18, 12, 12, 12, 18, 12, 504 |
| 2025 | 144 | 12 in each month |
| 2026 | 136 | 17, 17, 6, 11, 17, 11, 11, 12, 17, 11, 6, 0 |

The full stage encountered an arXiv transport failure, resumed successfully, and was then paused at **2,755 metadata rows** to prioritize the demo. Full sampling would require hundreds of additional rate-limited requests at the observed pagination rate, followed by approximately 15 minutes of CPU inference for the remaining 8,000 embeddings once metadata is ready. The full SQLite file passed integrity checking. Its 755 added rows are staged metadata only. Resume with `ingest --stage full`, then run indexing and evaluation with the commands above.

Generated artifacts and stage evaluation outputs stay under ignored `backend/data/`. Verification passed 62 backend tests, three frontend tests, TypeScript checking, dependency checks, and a Webpack production build. Turbopack's worker loopback connection was blocked in this environment. A production browser smoke test blocked external requests and verified multilingual search, both graph views, Hybrid, BM25, and mobile layout. [Evaluation guide](../evaluation/README.md)
