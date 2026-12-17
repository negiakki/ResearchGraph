# Retrieval evaluation

Phase 5 measured rank overlap, first-result agreement, coverage, and latency for six research needs in English, Hindi, and Hinglish. A separate AI-assisted title-and-abstract assessment of six English semantic top fives yielded **53.33% Precision@5** (16/30). Paper-level developer review is unconfirmed and there was no independent expert assessment. Equivalent BM25 relevance labels were not collected. [Phase 5 rankings, relevance, and timings](PHASE5_RESULTS.md)

## Phase 4.1 manual regression observations

Live browser requests against the unchanged 1,000-paper corpus returned 24 candidates for each semantic query below. These earlier observations describe retrieval order and the interface warning.

| Query | Best cosine | Observation |
| --- | ---: | --- |
| How can machine learning models learn from limited labelled data? | 0.703196 | The top paper was [Neural Networks Against (and For) Self-Training](https://arxiv.org/abs/2401.00575). |
| कम लेबल वाले डेटा से मशीन लर्निंग मॉडल कैसे सीख सकते हैं? | 0.723546 | The first two papers were [Neural Networks Against (and For) Self-Training](https://arxiv.org/abs/2401.00575) and [Building Efficient Universal Classifiers with Natural Language Inference](https://arxiv.org/abs/2312.17543). |
| Kam labelled data se machine learning model kaise train karein? | 0.705237 | The Hinglish query returned the same first two paper IDs as the Hindi query, in the same order. |
| Treatment of cardiovascular diseases in elderly patients | 0.569924 | The low-similarity warning appeared at the provisional 0.60 setting. All 24 results remained accessible. The top result concerned wearable-sensor computing for dementia agitation, a different subject from the query. |
| How can robots learn without human supervision? | 0.695626 | The first paper was [Subconscious Robotic Imitation Learning](https://arxiv.org/abs/2412.20368). Its title suggests related robotics work, but it does not establish an answer to the supervision question. |

The warning uses the highest cosine among the returned papers. Calibrate this display heuristic with judged in-domain, ambiguous and out-of-domain queries before using it to interpret relevance. The [corpus audit](CORPUS_AUDIT.md) describes the strong date and category selection effects to account for in Phase 5.

Phase 2 records live model probes and qualitative smoke retrieval. Phase 3 adds live endpoint timings and manual-judgment infrastructure.

## Phase 3 live API timings

One local Uvicorn run on December 17, 2026 used the existing 1,000-paper index, an active BharatGen key and query caching disabled. These are individual observations rather than a latency distribution.

| Check | Observed service time | Local retrieval | Query embedding | Result |
| --- | ---: | ---: | ---: | --- |
| English semantic, limited-label neural-network query | 804.68 ms | 16.56 ms | 788.08 ms | [Neural Networks Against (and For) Self-Training](https://arxiv.org/abs/2401.00575) at cosine 0.779449 |
| Equivalent Hindi semantic query | 322.41 ms | 8.32 ms | 314.06 ms | [Same first-ranked paper](https://arxiv.org/abs/2401.00575) at cosine 0.768457 |
| Keyword query, `self-training limited labels` | 3.21 ms | 3.21 ms | — | [Leveraging Self-Training and Variational Autoencoder for Agitation Detection](https://arxiv.org/abs/2412.19254) at BM25 14.137822 |
| English semantic, cs.LG and 2024, newest first | 257.63 ms | 3.53 ms | 254.07 ms | Five results, headed by [Deeply Learned Robust Matrix Completion](https://arxiv.org/abs/2501.00677) at cosine 0.646891 |

The compare endpoint returned five results per mode with 255.05 ms semantic and 5.06 ms keyword service time for the English query. The related-paper request returned ten neighbours in 15.14 ms over local HTTP. Search landscape returned 24 nodes, 50 edges and three communities in 335.65 ms over local HTTP. Paper neighbourhood returned 24 nodes, 54 edges and four communities in 17.95 ms over local HTTP. Both graph checks used a 0.65 cosine threshold.

Disabling the provider key in a separate application instance returned HTTP 503 for uncached semantic search. Keyword search, paper lookup, related papers and paper neighbourhood all returned HTTP 200 on the retained paper index. Cache hits and failed requests were verified through automated tests using a mock transport.

## Manual judgment format

`backend/evaluation/queries.jsonl` contains one query per line, with `id`, `query`, `language`, `topic`, `relevant_paper_ids`, optional `judgment_notes` and an optional `relevance_set_complete` flag. The stored queries are unjudged, represented by null relevance IDs. When judging, use IDs from the frozen catalog and record the corpus version, scope and rationale. Keep unjudged queries out of metric calculations.

`app.services.evaluation` provides Precision@K, Recall@K, MRR and wall-clock latency helpers. Precision uses K as its denominator. Recall is undefined until the relevance set is declared complete and has at least one item. Report a pooled set only with its scope clearly defined. The observed BM25 and cosine values use different scales and do not measure accuracy.

## Live BharatGen checks

Run `python -m scripts.probe_bharatgen` from `backend/` with the configured BharatGen key. The initial five calls on December 17, 2026 all returned HTTP 200.

| Request | Observed latency |
| --- | ---: |
| Single greeting | 0.912 s |
| A, English robot-learning text | 0.272 s |
| B, Hindi robot-learning text | 0.256 s |
| C, unrelated English architecture text | 0.251 s |
| Two-input batch, A and B | 0.414 s |

The API returned a JSON object with `data`, `model`, `object` and `usage`. Each `data` item contained `embedding`, `index` and `object`. The single-text index was `0` and the batch indices were `0` and `1`. Observed vectors contained 2,048 finite JSON floating-point values. Usage keys included `prompt_tokens`, `completion_tokens`, `total_tokens`, `prompt_tokens_details`, `completion_tokens_details` and `cost`. These calls returned no rate-limit or Retry-After headers. Input size limits, larger batch sizes and sustained throughput limits remain unknown. Latency includes round-trip time from this machine.

| Text | Content |
| --- | --- |
| A | Machine learning for autonomous robots. |
| B | स्वायत्त रोबोट के लिए मशीन लर्निंग। |
| C | The history of medieval European architecture. |

The A–B cosine was **0.970807**. The A–C cosine was **0.375159**. The translation pair scored higher in this three-text check. The scores are similarities and provide only a preliminary check of cross-language behavior.

The checked-in probe reproduced both cosines to six decimal places on a second run. Its single calls took 0.296–0.763 s and the batch took 0.429 s. Each returned batch vector matched the corresponding single-input vector with cosine 1.000000 to six decimal places.

## Retrieval smoke test on 1,000 papers

The CLI generated real query embeddings and returned five matches per query. These are the observed first-ranked results.

| Query | First-ranked paper | Category | Cosine |
| --- | --- | --- | ---: |
| Methods for training deep neural networks with limited labeled data. | [Neural Networks Against (and For) Self-Training: Classification with Small Labeled and Large Unlabeled Sets](https://arxiv.org/abs/2401.00575) | cs.CL | 0.779450 |
| कम लेबल वाले डेटा से गहरे न्यूरल नेटवर्क को प्रशिक्षित करने के तरीके। | [Neural Networks Against (and For) Self-Training: Classification with Small Labeled and Large Unlabeled Sets](https://arxiv.org/abs/2401.00575) | cs.CL | 0.768457 |
| Vision-based robot manipulation and grasp planning for unfamiliar objects. | [Semantic-based Loco-Manipulation for Human-Robot Collaboration in Industrial Environments](https://arxiv.org/abs/2312.14487) | cs.RO | 0.793017 |
| Defenses against phishing emails and malicious links. | [Detection and Prevention of Smishing Attacks](https://arxiv.org/abs/2501.00260) | cs.CR | 0.704142 |

Both machine-learning queries shared the first four results in the same order. The first-ranked paper directly addresses the small-labeled-set part of the query. The robotics top five all came from cs.RO, and a multi-embodiment grasping paper ranked third. The security result at rank one addresses SMS phishing. Email-specific coverage varied, and a malicious-URL classification paper ranked fifth. This inspection used titles and scope, with no formal relevance labels.

## Candidate query set

| Case | Query |
| --- | --- |
| English | How can robots learn to perform tasks without human supervision? |
| Hindi | रोबोट बिना मानव सहायता के काम करना कैसे सीख सकते हैं? |
| Hinglish, exploratory | Robots bina insaan ki madad ke naye tasks kaise seekh sakte hain? |
| Paraphrase | Methods that teach robots new manipulation skills from their own experience |
| Ambiguous | Transformers |
| Unrelated | How do coral reefs recover after bleaching? |

## Method

Freeze the corpus, index identity, query wording and evaluation cutoffs. Run semantic retrieval and the deterministic keyword baseline on the same corpus and filters. Pool both systems' candidates, hide rank and system name, and manually judge each document against a written interpretation of the query. Record the paper ID, relevance label and rationale. For ambiguous queries, record the intended interpretation before judging.

Report Precision@K, Reciprocal Rank per query and Mean Reciprocal Rank across queries. Report Recall@K only when the relevant-document denominator is supported by the judgments and identify any pooled denominator explicitly. For intentionally unrelated queries, report false positives under the chosen relevance threshold and omit recall when no relevant documents are known. Measure wall-clock retrieval latency on the same environment, with query embedding time identified separately.

The initial dataset and manual judgments will limit generalizability. Report outcomes by language and query type. Treat Hinglish and other Indian-language coverage as exploratory until there is sufficient evidence.
