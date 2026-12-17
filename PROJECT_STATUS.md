# Project status

## Overview and current phase

ResearchGraph is a multilingual literature discovery and graph exploration framework for computer science. The hackathon submission is preserved. Phase 09 freezes the independent 10,000-paper application on `codex/post-submission-development` for the university demo and prepares its separate release.

## Phase 09 evaluation and freeze

- Release preparation added the MIT license for original source and aligned the installation and publishing commands to the proposed `independent-v2` remote branch. Publication awaits approval. Third-party materials retain their own terms.
- Revalidated the seed, pilot and 10,000-paper index, their mappings and checkpoints, and the pinned quantized E5-small files. The final production smoke passed with external requests blocked, including related-paper lookup, both graph modes, saved papers, citation export, history, mobile statistics and semantic error recovery.
- Preserved the full 419-pair review pool and published the grades for 25 blinded title-and-abstract pairs across three English case studies. The AI-assisted sample has no independent human review. Rank-ten relevance metrics remain pending. Confirmed all six tested Hindi BM25 misses have zero shared FTS terms and Hybrid retained their semantic ordering.
- Rechecked all 64 backend and six frontend tests, dependency consistency, TypeScript and the Webpack build. Verified GitHub master at the original submission SHA, with no configured key matches or generated model and corpus files in the release changes. No remote was modified.
- [Release audit, dataset storage, comparative evaluation and release commands](docs/PHASE9.md) · [Reproducible setup](docs/INSTALL.md)

## Phase 7B and Phase 8

- The 10,000-paper E5-small corpus is validated and active. It has 1,250 papers in each of eight categories across 2020–2026. The run reused 2,000 checkpoints and generated the remaining 8,000 vectors with zero failures. The seed, pilot, and BharatGen submission artifacts remain separate.
- Saved papers, BibTeX and APA-style citation copying, BibTeX file export, research trails, and indexed corpus statistics passed the offline production browser smoke test. The local launcher picks the largest fully validated stage.
- The expanded evaluation recorded 126 rankings and 419 unjudged pairs. Median semantic, BM25, and hybrid service times on the original multilingual wordings were 38.03, 20.01, and 43.08 ms. The submitted Precision@5 remains intact. No new relevance precision is claimed.
- Verified 64 backend and six frontend tests, dependency checks, TypeScript checking, the Webpack production build, and desktop/mobile browser flows. [Launch, verified results, and five demo queries](docs/PHASE8.md)

## Phase 7 local demonstration

- The submitted checkpoint, prior evaluation, and original 1,000 BharatGen vectors remain intact. No new BharatGen request was made.
- Quantized multilingual E5-small is the demo model. The 1,000 submitted metadata rows now have 1,000 independently generated and validated 384-dimensional local vectors. The original model and artifacts remain usable on their own provider.
- E5-small, E5-base, and BGE-M3 ran the same 128-paper comparison offline from verified pinned weights. E5-small was fastest at 7.87 papers/s. BGE-M3 had the highest cross-language sample overlap at 3.72/5. Human relevance remains unmeasured for the candidate comparison.
- The application supports local English, Hindi, and Hinglish search, independent BM25, RRF hybrid ranking, and semantic graphs. Model identity and indexed count are visible. An offline browser smoke test covered those flows, paper neighbourhood, and mobile layout.
- The 2,000-paper pilot passed SQLite, vector, mapping, and sampling checks across all eight categories and 2020–2026. It generated 1,000 new 384-dimensional vectors in 112 seconds and reused all 1,000 seed vectors.
- The rate-limited 10,000-paper stage was paused at 2,755 metadata rows after recovery from a transport failure. Its separate database retains 2,000 verified local checkpoints. The verified 1,000- and 2,000-paper indexes remain ready for the demonstration.
- The seed benchmark recorded 2.33/5 and 4.44/10 mean cross-language overlap, 13/18 exact top-result agreements, and 8.44 ms median semantic service time. Exact local Precision@5 is pending fresh judgments for unmatched papers. [Resume, launch, and verified results](docs/PHASE7.md)

## Phase 6 status

- The local `submission-embeddathon` tag pins `fbea08b43087cc417c751ebb64dd9ff3bdb49ae5`. The submitted SQLite and NPZ were backed up locally in `backend/data/submission-fbea08b/`. The equivalent development clone is in `backend/data/phase6-development/`.
- A one-request BharatGen probe returned HTTP 200, validated a finite 2,048-dimensional vector, and took 1,603.7 ms. The project owner confirmed no post-submission authorization for bulk access or retention. The corpus remains 1,000 papers, 1,000 reused embeddings, zero new corpus vectors, and an 8,553,850-byte index.
- Analysis found thin direct coverage for low-resource translation, an observable ranking failure for object detection, and limited direct coverage plus a ranking mismatch for phishing detection. The submitted 53.33% Precision@5 and all previous judgments are preserved.
- The dry-run stratified expansion and additive metadata checkpoints are prepared. The 10,000-paper stage requires a validated 2,000-paper pilot. Neither stage ran.
- The frozen held-out set contains 24 English needs. Offline BM25 produced 24 ranked lists and a 120-row deduplicated depth-five review pool with blank judgments. The backend suite passed 60 tests, the three frontend tests passed, and frontend type checking and production build passed. [Full Phase 6 report](docs/PHASE6.md)

## Phase 5 submission readiness

- One live BharatGen probe around 20:20 IST returned HTTP 200 in 1,993 ms and validated 2,048 dimensions. Provider access is time-dependent. Check it before the live demonstration.
- Completed 18 semantic and 18 BM25 searches across six needs in English, Hindi, and Hinglish. Mean pairwise semantic overlap was 3.94 of 5 and 8.06 of 10 with 12/18 first-result agreements. BM25 overlap was 0.78 and 1.94 with 3/18 agreements. Median service time was 351.92 ms semantic and 21.00 ms BM25. No human relevance labels were collected. The query cache was explicitly disabled. [Full results](docs/PHASE5_RESULTS.md)
- The 1,000 SQLite vectors and exported NPZ matched the Phase 4.1 checksums. SQLite integrity passed.
- Verified 56 backend tests, 3 frontend tests, dependency consistency, TypeScript checking, and the Next.js production build.
- The README documents fresh-clone reproduction, local artifact requirements, limitations, and the API dependency. The demo includes a timed script and an outage plan. [README](README.md) · [Demo](docs/DEMO.md)
- Local branch `master` tracks `origin/master` at the [GitHub repository](https://github.com/negiakki/ResearchGraph). Phase 4.1 and Phase 5 are published there. GitHub reported public visibility during the compliance pass.

## Embeddathon compliance

- The README enumerates Param 2 call sites and their endpoint, input, batching, and dimensions. The existing backend is the sole model caller.
- The [evaluation directory](evaluation/) contains all 18 fixed queries, 36 observed outputs, timing and agreement references, and a 30-row English semantic top-five sheet with a standard-library Precision@5 scorer.
- The original blank sheet is preserved. The separate [completed sheet](evaluation/english_relevance_top5_completed.csv) yielded **53.33% macro Precision@5** on six English semantic queries (16/30). The project owner supplied AI-assisted title-and-abstract judgments. Paper-level developer review is unconfirmed. No independent expert assessment or equivalent BM25 relevance judgments were collected.
- The evaluation and documentation are ready for submission with these qualifications. The score covers a small English sample from a 1,000-paper corpus concentrated in December 2023 and 2024. Abstract-based judgments can confuse closely related research tasks. New semantic queries still require BharatGen access.

## Phase 4.1 refinements

- Discover identifies the Computer Science scope. A display-only warning appears when the best returned cosine is below `NEXT_PUBLIC_LOW_SIMILARITY_THRESHOLD` (default **0.60**). Results stay accessible and BM25 keeps its own scoring behavior. The cutoff is provisional and requires human relevance calibration.
- Explore uses bounded node sizes for landscape query similarity, a visible top-match marker and a distinct neighbourhood centre. Hover and the keyboard paper list show year and available similarity scores. Community focus highlights group nodes and internal edges while preserving graph and view controls.
- Community detection is unchanged. Labels use graph-local title-weighted TF-IDF across paper titles and abstracts, with unique ID and category fallbacks. Secondary text and inline explanations are clearer within the existing dark design.
- Corpus audit confirmed 496 papers from December 2023 and 504 from December 2024, with 125 papers per selected primary category. Newest-first quota selection explains the year-end skew. [Full distribution and limitations](docs/CORPUS_AUDIT.md)

## Implemented

- **Discover (`/`)** supports English and Hindi semantic search, BM25 keyword search, category and year filters, result ordering and local expansion of the returned top 24. Results show abstracts, source links, source categories, measured latency and mode-specific scores.
- **Explore (`/explore`, `/explore?paper=<id>`)** presents search landscapes and paper neighbourhoods using actual API graph responses. Cytoscape supports pan, zoom, node drag, selection, neighbour highlighting, fit, view reset, labels and fullscreen. The inspector includes a keyboard-operable list of graph papers, community focus and full paper details.
- **Library (`/library`)** browses the 1,000-paper arXiv catalog with backend offset pagination, category counts and publication-year filters.
- **Benchmark (`/benchmark`)** displays actual semantic and BM25 rankings, measured times and overlaps. The English semantic relevance assessment is documented separately.
- The shell uses local Geist typography with Devanagari fallbacks, original node-link branding, Lucide controls, a persistent desktop sidebar and a mobile navigation drawer. The typed API client validates payloads, cancels superseded requests and shows actionable error states.

## Integration and data

- **1,000 papers, 1,000 indexed, 0 pending.** The 2,048-dimensional BharatGen index matched its Phase 3 SHA-256. The frontend calls FastAPI only.
- Live browser tests returned actual English and Hindi semantic results, displayed the original abstracts, and opened an arXiv source link. Keyword search, Library, related papers and paper neighbourhoods use the existing backend services.
- Category and year options are derived from the backend. Search-landscape context is kept in the current browser tab so a user can return from a paper graph. The optional persistent query cache is still disabled by default.

## Verification

- 53 backend tests and `pip check` passed. Frontend `npm run typecheck` and `npm run build` passed with Next.js 16.5.3. This project has no frontend lint script.
- Playwright with installed Chrome passed the discovery, graph, Library and English/Hindi Benchmark workflows against the production build with zero browser runtime errors. It also verified the explicit keyword switch against a separate keyless FastAPI instance after HTTP 503, while Library and retained-index paper graphs stayed usable.
- The tested landscape returned 24 nodes, 48 semantic edges and 5 communities. The tested neighbourhood returned 24 nodes, 56 semantic edges and 4 communities. One English Benchmark run returned 8 papers per branch at 448 ms semantic and 23 ms keyword. These are single-run times.
- Checked layout at **1440, 1280, 768 and 390 px** with no horizontal overflow. Inspected real desktop and mobile captures, removed the misplaced desktop menu control, and refined graph sizing and legibility.
- Local captures are in `backend/data/phase4-screenshots/`. [API integration contract](docs/API_CONTRACT.md#frontend-integration) · [Demonstration workflow](docs/DEMO.md)

Phase 4.1 verification covered 56 backend tests and 3 focused frontend tests, dependency checks, frontend type checking and production build. Live browser searches reproduced the same first two Hindi and Hinglish papers. The cardiovascular query showed the warning at 0.569924 and kept all 24 returned matches available. The robotics query led with an imitation-learning paper. The ordered 1,000 SQLite paper vectors and exported NPZ matched their pre-change SHA-256 checksums. [Regression observations for Phase 5](docs/EVALUATION.md#phase-41-manual-regression-observations)

The browser also verified graph hover, selection, keyboard paper navigation, community focus and the distinct neighbourhood centre. The tested robotics graph had 24 nodes, 55 edges and four distinct labels. BM25 and category/year filters worked, and the layout fit at 1440, 1280, 768 and 390 px, including a touch-opened graph tooltip. A separate keyless backend produced the expected HTTP 503, with explicit keyword recovery and paper neighbourhoods still working.

## Limitations and decisions

Discover shows up to 24 returned results with local expansion. Library has true backend pagination and publication-date ordering. The current controls select one primary category at a time. The graph uses cosine relationships and algorithmic communities whose membership can change with the context and threshold.

Uncached semantic search and new search landscapes need live BharatGen access. Paper browsing and keyword search use SQLite. Related papers and neighbourhoods depend on the retained index and permission to use it. A page reload clears in-memory query and landscape context. Paper neighbourhood links remain usable by ID.

## Run locally

Start FastAPI from a terminal at the repository root.

```powershell
Set-Location backend
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Run the workstation in a second terminal at the repository root.

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev -- --hostname 127.0.0.1 --port 3000
```

Open [ResearchGraph](http://127.0.0.1:3000). Configure a different public FastAPI origin with `NEXT_PUBLIC_API_BASE_URL` in `frontend/.env.local`.

## Latest Git checkpoint

`submission-embeddathon` is the submitted version. For the local Phase 6 checkpoint, run `git log -1 codex/post-submission-development`.

## Phase 6 continuation

The held-out pool is ready for human review. Corpus expansion and held-out semantic retrieval require organizer authorization for post-submission BharatGen use and retention.
