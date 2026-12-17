# Phase 5 live retrieval results

Started **2026-12-17T20:21:15+05:30** on the verified 1,000-paper index. A separate preflight around 20:20 IST returned HTTP 200 in 1,993 ms and validated the 2,048-dimensional response. All 18 semantic and 18 BM25 runs below used real retrieval.

## Method

[Query set](../evaluation/queries.jsonl) fixes English, Hindi, and Hinglish wording for six information needs. Each query requested top 10, relevance sort, and no category or date filters. The first five form the top-5 list. The existing FastAPI search endpoint ran in-process, with real BharatGen requests for semantic retrieval and SQLite FTS5 for BM25. The persistent query cache was explicitly disabled. The [recorded outputs](../evaluation/product_outputs.jsonl) contain paper IDs, titles, links, and timing observations.

Overlap counts shared arXiv IDs between the two returned prefixes. Top-1 agreement counts identical first-ranked paper IDs. Empty results contribute zero overlap and no top-1 agreement. These comparisons describe cross-language consistency and coverage. Relevance precision is measured separately on six English semantic queries.

## English semantic relevance

The project owner supplied [AI-assisted title-and-abstract judgments](../evaluation/english_relevance_top5_completed.csv) for the five semantic hits per query. A result is relevant if it directly addresses the research question or provides a substantially useful method for answering it. Tangential results and results addressing another research task are nonrelevant. Paper-level developer review is unconfirmed. Query IDs, ranks, paper IDs, and scoring were verified. No independent expert assessment was conducted.

| English query | Relevant at 5 | Precision@5 |
| --- | ---: | ---: |
| Limited labelled data | 3/5 | 60% |
| Robotic manipulation from demonstrations | 4/5 | 80% |
| Phishing detection | 3/5 | 60% |
| Low-resource machine translation | 0/5 | 0% |
| Object detection | 2/5 | 40% |
| Shortest-path algorithms | 4/5 | 80% |
| **Overall** | **16/30** | **53.33% macro** |

BM25 relevance judgments were not collected, so these labels support a semantic Precision@5 estimate only. The corpus has 1,000 papers, all from December 2023 or December 2024. The judged sample is small and covers titles and abstracts only. Closely related tasks can be hard to distinguish, as the translation and object-detection results illustrate. New semantic queries require BharatGen API availability.

## Cross-language agreement

| Mode | Language pair | Mean shared top 5 | Mean shared top 10 | Same top paper |
| --- | --- | ---: | ---: | ---: |
| Semantic | English / Hindi | 3.83 | 8.50 | 4/6 |
| Semantic | English / Hinglish | 3.83 | 7.50 | 4/6 |
| Semantic | Hindi / Hinglish | 4.17 | 8.17 | 4/6 |
| BM25 | English / Hindi | 0.00 | 0.00 | 0/6 |
| BM25 | English / Hinglish | 2.33 | 5.83 | 3/6 |
| BM25 | Hindi / Hinglish | 0.00 | 0.00 | 0/6 |

Across the 18 topic-and-language pairs, mean overlap was **3.94 at 5** and **8.06 at 10** for semantic retrieval, with **12/18** identical top results. For BM25 the corresponding figures were **0.78**, **1.94**, and **3/18**.

## Semantic versus BM25 for the same wording

| Query language | Semantic runs with results | BM25 runs with results | Mean shared top 5 | Mean shared top 10 | Same top paper |
| --- | ---: | ---: | ---: | ---: | ---: |
| English | 6/6 | 6/6 | 2.17 | 3.00 | 2/6 |
| Hindi | 6/6 | 0/6 | 0.00 | 0.00 | 0/6 |
| Hinglish | 6/6 | 6/6 | 2.17 | 2.67 | 0/6 |

## Measured latency

Single run per wording. Milliseconds reported by FastAPI exclude browser/network transport to FastAPI, and semantic service time includes the upstream embedding request. Empty BM25 responses are included.

| Mode | Queries | Median service ms | Service min–max ms | Median local retrieval ms | Median embedding ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Semantic | 18 | 351.92 | 313.42–1338.07 | 12.04 | 340.51 |
| BM25 | 18 | 21.00 | 1.82–85.66 | 21.00 | — |

## Per-query rankings

Each group below lists the top five IDs and the continuation through rank ten. Links point to the original arXiv records. The final column shows the observed per-request timing.

### Learning with limited labels

**English.** How can machine learning models learn from limited labelled data?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2401.00575](https://arxiv.org/abs/2401.00575), [2501.00125](https://arxiv.org/abs/2501.00125), [2401.00532](https://arxiv.org/abs/2401.00532), [2312.15058](https://arxiv.org/abs/2312.15058), [2401.01377](https://arxiv.org/abs/2401.01377) | [2501.00162](https://arxiv.org/abs/2501.00162), [2501.00340](https://arxiv.org/abs/2501.00340), [2312.17543](https://arxiv.org/abs/2312.17543), [2401.00031](https://arxiv.org/abs/2401.00031), [2501.00522](https://arxiv.org/abs/2501.00522) | 1338.07 / 11.99 / 1326.03 |
| BM25 | [2312.15910](https://arxiv.org/abs/2312.15910), [2412.15991](https://arxiv.org/abs/2412.15991), [2312.17270](https://arxiv.org/abs/2312.17270), [2412.21061](https://arxiv.org/abs/2412.21061), [2312.15161](https://arxiv.org/abs/2312.15161) | [2312.17535](https://arxiv.org/abs/2312.17535), [2401.02978](https://arxiv.org/abs/2401.02978), [2501.00532](https://arxiv.org/abs/2501.00532), [2412.20573](https://arxiv.org/abs/2412.20573), [2501.00085](https://arxiv.org/abs/2501.00085) | 26.96 / 26.96 / — |

**Hindi.** कम लेबल वाले डेटा से मशीन लर्निंग मॉडल कैसे सीख सकते हैं?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2401.00575](https://arxiv.org/abs/2401.00575), [2312.17543](https://arxiv.org/abs/2312.17543), [2501.00125](https://arxiv.org/abs/2501.00125), [2401.01377](https://arxiv.org/abs/2401.01377), [2501.00340](https://arxiv.org/abs/2501.00340) | [2501.00162](https://arxiv.org/abs/2501.00162), [2501.00522](https://arxiv.org/abs/2501.00522), [2401.00031](https://arxiv.org/abs/2401.00031), [2401.00532](https://arxiv.org/abs/2401.00532), [2312.15058](https://arxiv.org/abs/2312.15058) | 355.28 / 10.63 / 344.60 |
| BM25 | — | — | 4.89 / 4.89 / — |

**Hinglish.** Kam labelled data se machine learning model kaise train karein?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2401.00575](https://arxiv.org/abs/2401.00575), [2312.17543](https://arxiv.org/abs/2312.17543), [2501.00340](https://arxiv.org/abs/2501.00340), [2501.00125](https://arxiv.org/abs/2501.00125), [2401.00368](https://arxiv.org/abs/2401.00368) | [2401.00031](https://arxiv.org/abs/2401.00031), [2312.15058](https://arxiv.org/abs/2312.15058), [2412.15920](https://arxiv.org/abs/2412.15920), [2312.17679](https://arxiv.org/abs/2312.17679), [2412.18975](https://arxiv.org/abs/2412.18975) | 777.66 / 14.68 / 762.93 |
| BM25 | [2312.15614](https://arxiv.org/abs/2312.15614), [2501.00125](https://arxiv.org/abs/2501.00125), [2312.15223](https://arxiv.org/abs/2312.15223), [2412.18990](https://arxiv.org/abs/2412.18990), [2404.01584](https://arxiv.org/abs/2404.01584) | [2412.21061](https://arxiv.org/abs/2412.21061), [2312.16634](https://arxiv.org/abs/2312.16634), [2412.15676](https://arxiv.org/abs/2412.15676), [2412.21030](https://arxiv.org/abs/2412.21030), [2312.15536](https://arxiv.org/abs/2312.15536) | 46.09 / 46.09 / — |

### Robotic learning from demonstrations

**English.** How can robots learn manipulation tasks from human demonstrations?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2312.15346](https://arxiv.org/abs/2312.15346), [2312.14487](https://arxiv.org/abs/2312.14487), [2412.20573](https://arxiv.org/abs/2412.20573), [2401.00025](https://arxiv.org/abs/2401.00025), [2412.20368](https://arxiv.org/abs/2412.20368) | [2412.19159](https://arxiv.org/abs/2412.19159), [2412.19153](https://arxiv.org/abs/2412.19153), [2312.15160](https://arxiv.org/abs/2312.15160), [2312.14634](https://arxiv.org/abs/2312.14634), [2501.00381](https://arxiv.org/abs/2501.00381) | 314.41 / 14.47 / 299.89 |
| BM25 | [2312.15346](https://arxiv.org/abs/2312.15346), [2412.20573](https://arxiv.org/abs/2412.20573), [2401.00025](https://arxiv.org/abs/2401.00025), [2412.20226](https://arxiv.org/abs/2412.20226), [2312.14487](https://arxiv.org/abs/2312.14487) | [2312.15204](https://arxiv.org/abs/2312.15204), [2501.01443](https://arxiv.org/abs/2501.01443), [2412.20998](https://arxiv.org/abs/2412.20998), [2312.17110](https://arxiv.org/abs/2312.17110), [2412.19159](https://arxiv.org/abs/2412.19159) | 68.28 / 68.28 / — |

**Hindi.** रोबोट मानव प्रदर्शनों से वस्तुओं को संभालने के काम कैसे सीख सकते हैं?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2312.15346](https://arxiv.org/abs/2312.15346), [2312.14487](https://arxiv.org/abs/2312.14487), [2412.20368](https://arxiv.org/abs/2412.20368), [2412.19159](https://arxiv.org/abs/2412.19159), [2312.14634](https://arxiv.org/abs/2312.14634) | [2412.20573](https://arxiv.org/abs/2412.20573), [2312.15160](https://arxiv.org/abs/2312.15160), [2312.15844](https://arxiv.org/abs/2312.15844), [2412.20770](https://arxiv.org/abs/2412.20770), [2412.20632](https://arxiv.org/abs/2412.20632) | 344.54 / 11.01 / 333.48 |
| BM25 | — | — | 2.49 / 2.49 / — |

**Hinglish.** Robots human demonstrations se objects ko handle karne ke tasks kaise seekh sakte hain?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2312.14487](https://arxiv.org/abs/2312.14487), [2312.15346](https://arxiv.org/abs/2312.15346), [2312.14634](https://arxiv.org/abs/2312.14634), [2412.20770](https://arxiv.org/abs/2412.20770), [2412.20368](https://arxiv.org/abs/2412.20368) | [2312.15844](https://arxiv.org/abs/2312.15844), [2412.20632](https://arxiv.org/abs/2412.20632), [2312.15160](https://arxiv.org/abs/2312.15160), [2412.20429](https://arxiv.org/abs/2412.20429), [2412.19153](https://arxiv.org/abs/2412.19153) | 356.33 / 10.61 / 345.67 |
| BM25 | [2312.15346](https://arxiv.org/abs/2312.15346), [2412.20226](https://arxiv.org/abs/2412.20226), [2312.14634](https://arxiv.org/abs/2312.14634), [2312.15223](https://arxiv.org/abs/2312.15223), [2501.00125](https://arxiv.org/abs/2501.00125) | [2312.14487](https://arxiv.org/abs/2312.14487), [2312.15844](https://arxiv.org/abs/2312.15844), [2401.00025](https://arxiv.org/abs/2401.00025), [2412.20573](https://arxiv.org/abs/2412.20573), [2412.17200](https://arxiv.org/abs/2412.17200) | 64.11 / 64.11 / — |

### Phishing email detection

**English.** How can phishing emails and malicious links be detected?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2501.00260](https://arxiv.org/abs/2501.00260), [2412.18485](https://arxiv.org/abs/2412.18485), [2412.18488](https://arxiv.org/abs/2412.18488), [2501.00356](https://arxiv.org/abs/2501.00356), [2401.00414](https://arxiv.org/abs/2401.00414) | [2401.01376](https://arxiv.org/abs/2401.01376), [2412.18171](https://arxiv.org/abs/2412.18171), [2501.03250](https://arxiv.org/abs/2501.03250), [2312.17356](https://arxiv.org/abs/2312.17356), [2412.20406](https://arxiv.org/abs/2412.20406) | 318.45 / 11.89 / 306.49 |
| BM25 | [2412.18485](https://arxiv.org/abs/2412.18485), [2412.18488](https://arxiv.org/abs/2412.18488), [2501.00356](https://arxiv.org/abs/2501.00356), [2312.16854](https://arxiv.org/abs/2312.16854), [2412.18998](https://arxiv.org/abs/2412.18998) | [2501.00260](https://arxiv.org/abs/2501.00260), [2312.16200](https://arxiv.org/abs/2312.16200), [2412.17776](https://arxiv.org/abs/2412.17776), [2412.20866](https://arxiv.org/abs/2412.20866), [2401.00062](https://arxiv.org/abs/2401.00062) | 85.66 / 85.66 / — |

**Hindi.** फ़िशिंग ईमेल और दुर्भावनापूर्ण लिंक कैसे पहचाने जा सकते हैं?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2501.00260](https://arxiv.org/abs/2501.00260), [2412.18485](https://arxiv.org/abs/2412.18485), [2412.18488](https://arxiv.org/abs/2412.18488), [2501.00356](https://arxiv.org/abs/2501.00356), [2412.20406](https://arxiv.org/abs/2412.20406) | [2401.00414](https://arxiv.org/abs/2401.00414), [2412.18171](https://arxiv.org/abs/2412.18171), [2501.03250](https://arxiv.org/abs/2501.03250), [2412.18990](https://arxiv.org/abs/2412.18990), [2401.02974](https://arxiv.org/abs/2401.02974) | 348.57 / 12.08 / 336.43 |
| BM25 | — | — | 2.16 / 2.16 / — |

**Hinglish.** Phishing emails aur malicious links kaise detect kar sakte hain?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2501.00260](https://arxiv.org/abs/2501.00260), [2412.18485](https://arxiv.org/abs/2412.18485), [2412.18488](https://arxiv.org/abs/2412.18488), [2501.00356](https://arxiv.org/abs/2501.00356), [2412.18171](https://arxiv.org/abs/2412.18171) | [2401.02974](https://arxiv.org/abs/2401.02974), [2412.20406](https://arxiv.org/abs/2412.20406), [2501.03250](https://arxiv.org/abs/2501.03250), [2312.17356](https://arxiv.org/abs/2312.17356), [2412.18990](https://arxiv.org/abs/2412.18990) | 532.15 / 13.40 / 518.66 |
| BM25 | [2412.18485](https://arxiv.org/abs/2412.18485), [2412.18488](https://arxiv.org/abs/2412.18488), [2501.00356](https://arxiv.org/abs/2501.00356), [2312.16854](https://arxiv.org/abs/2312.16854), [2501.00260](https://arxiv.org/abs/2501.00260) | [2412.18123](https://arxiv.org/abs/2412.18123), [2412.17776](https://arxiv.org/abs/2412.17776), [2412.18828](https://arxiv.org/abs/2412.18828), [2412.18998](https://arxiv.org/abs/2412.18998), [2401.02974](https://arxiv.org/abs/2401.02974) | 59.19 / 59.19 / — |

### Machine translation for low-resource languages

**English.** How can machine translation be improved for low-resource languages?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2501.00425](https://arxiv.org/abs/2501.00425), [2412.21140](https://arxiv.org/abs/2412.21140), [2501.00522](https://arxiv.org/abs/2501.00522), [2501.00529](https://arxiv.org/abs/2501.00529), [2501.00593](https://arxiv.org/abs/2501.00593) | [2412.20597](https://arxiv.org/abs/2412.20597), [2401.00368](https://arxiv.org/abs/2401.00368), [2312.17535](https://arxiv.org/abs/2312.17535), [2501.00334](https://arxiv.org/abs/2501.00334), [2412.17744](https://arxiv.org/abs/2412.17744) | 342.30 / 14.07 / 328.18 |
| BM25 | [2501.00425](https://arxiv.org/abs/2501.00425), [2501.00529](https://arxiv.org/abs/2501.00529), [2402.01641](https://arxiv.org/abs/2402.01641), [2401.00020](https://arxiv.org/abs/2401.00020), [2401.00177](https://arxiv.org/abs/2401.00177) | [2412.20271](https://arxiv.org/abs/2412.20271), [2412.17744](https://arxiv.org/abs/2412.17744), [2412.20367](https://arxiv.org/abs/2412.20367), [2501.00269](https://arxiv.org/abs/2501.00269), [2412.21156](https://arxiv.org/abs/2412.21156) | 80.23 / 80.23 / — |

**Hindi.** कम संसाधनों वाली भाषाओं के लिए मशीन अनुवाद कैसे बेहतर बनाया जा सकता है?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2412.21140](https://arxiv.org/abs/2412.21140), [2501.00425](https://arxiv.org/abs/2501.00425), [2501.00522](https://arxiv.org/abs/2501.00522), [2501.00529](https://arxiv.org/abs/2501.00529), [2501.00593](https://arxiv.org/abs/2501.00593) | [2401.00368](https://arxiv.org/abs/2401.00368), [2412.20597](https://arxiv.org/abs/2412.20597), [2312.17543](https://arxiv.org/abs/2312.17543), [2401.00210](https://arxiv.org/abs/2401.00210), [2401.00907](https://arxiv.org/abs/2401.00907) | 478.14 / 15.26 / 462.83 |
| BM25 | — | — | 2.03 / 2.03 / — |

**Hinglish.** Low-resource languages ke liye machine translation kaise improve kar sakte hain?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2412.21140](https://arxiv.org/abs/2412.21140), [2501.00425](https://arxiv.org/abs/2501.00425), [2501.00593](https://arxiv.org/abs/2501.00593), [2501.00522](https://arxiv.org/abs/2501.00522), [2501.00529](https://arxiv.org/abs/2501.00529) | [2412.20597](https://arxiv.org/abs/2412.20597), [2401.00368](https://arxiv.org/abs/2401.00368), [2401.00907](https://arxiv.org/abs/2401.00907), [2501.00274](https://arxiv.org/abs/2501.00274), [2312.17543](https://arxiv.org/abs/2312.17543) | 413.63 / 10.39 / 403.17 |
| BM25 | [2501.00529](https://arxiv.org/abs/2501.00529), [2501.00425](https://arxiv.org/abs/2501.00425), [2401.00020](https://arxiv.org/abs/2401.00020), [2501.00527](https://arxiv.org/abs/2501.00527), [2401.00288](https://arxiv.org/abs/2401.00288) | [2401.00177](https://arxiv.org/abs/2401.00177), [2412.17744](https://arxiv.org/abs/2412.17744), [2412.20367](https://arxiv.org/abs/2412.20367), [2501.00365](https://arxiv.org/abs/2501.00365), [2412.20271](https://arxiv.org/abs/2412.20271) | 7.30 / 7.30 / — |

### Deep learning for image object detection

**English.** How can deep learning detect objects in images?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2401.00127](https://arxiv.org/abs/2401.00127), [2401.00320](https://arxiv.org/abs/2401.00320), [2501.00360](https://arxiv.org/abs/2501.00360), [2401.00094](https://arxiv.org/abs/2401.00094), [2401.00248](https://arxiv.org/abs/2401.00248) | [2401.00421](https://arxiv.org/abs/2401.00421), [2312.14677](https://arxiv.org/abs/2312.14677), [2312.16741](https://arxiv.org/abs/2312.16741), [2501.00426](https://arxiv.org/abs/2501.00426), [2501.01993](https://arxiv.org/abs/2501.01993) | 319.07 / 13.99 / 305.04 |
| BM25 | [2401.00405](https://arxiv.org/abs/2401.00405), [2412.16336](https://arxiv.org/abs/2412.16336), [2401.00237](https://arxiv.org/abs/2401.00237), [2501.00669](https://arxiv.org/abs/2501.00669), [2501.00360](https://arxiv.org/abs/2501.00360) | [2312.15844](https://arxiv.org/abs/2312.15844), [2501.00625](https://arxiv.org/abs/2501.00625), [2401.00442](https://arxiv.org/abs/2401.00442), [2501.00296](https://arxiv.org/abs/2501.00296), [2501.03250](https://arxiv.org/abs/2501.03250) | 79.49 / 79.49 / — |

**Hindi.** डीप लर्निंग से चित्रों में वस्तुओं का पता कैसे लगाया जा सकता है?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2401.00320](https://arxiv.org/abs/2401.00320), [2401.00127](https://arxiv.org/abs/2401.00127), [2401.00421](https://arxiv.org/abs/2401.00421), [2401.00094](https://arxiv.org/abs/2401.00094), [2501.00360](https://arxiv.org/abs/2501.00360) | [2401.00248](https://arxiv.org/abs/2401.00248), [2312.16741](https://arxiv.org/abs/2312.16741), [2312.15844](https://arxiv.org/abs/2312.15844), [2501.01993](https://arxiv.org/abs/2501.01993), [2501.00426](https://arxiv.org/abs/2501.00426) | 787.72 / 12.93 / 774.72 |
| BM25 | — | — | 1.82 / 1.82 / — |

**Hinglish.** Deep learning se images mein objects kaise detect kar sakte hain?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2401.00127](https://arxiv.org/abs/2401.00127), [2401.00320](https://arxiv.org/abs/2401.00320), [2401.00094](https://arxiv.org/abs/2401.00094), [2401.00421](https://arxiv.org/abs/2401.00421), [2401.00248](https://arxiv.org/abs/2401.00248) | [2501.00360](https://arxiv.org/abs/2501.00360), [2312.16741](https://arxiv.org/abs/2312.16741), [2312.14677](https://arxiv.org/abs/2312.14677), [2501.00426](https://arxiv.org/abs/2501.00426), [2501.00192](https://arxiv.org/abs/2501.00192) | 313.42 / 11.08 / 302.27 |
| BM25 | [2312.15536](https://arxiv.org/abs/2312.15536), [2401.00237](https://arxiv.org/abs/2401.00237), [2501.00125](https://arxiv.org/abs/2501.00125), [2312.15844](https://arxiv.org/abs/2312.15844), [2501.00625](https://arxiv.org/abs/2501.00625) | [2401.00442](https://arxiv.org/abs/2401.00442), [2401.00405](https://arxiv.org/abs/2401.00405), [2312.15223](https://arxiv.org/abs/2312.15223), [2501.03250](https://arxiv.org/abs/2501.03250), [2501.00296](https://arxiv.org/abs/2501.00296) | 8.01 / 8.01 / — |

### Efficient shortest-path algorithms

**English.** Which efficient algorithms find shortest paths in large graphs?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2412.15122](https://arxiv.org/abs/2412.15122), [2312.04235](https://arxiv.org/abs/2312.04235), [2312.05505](https://arxiv.org/abs/2312.05505), [2412.10287](https://arxiv.org/abs/2412.10287), [2412.18008](https://arxiv.org/abs/2412.18008) | [2312.04123](https://arxiv.org/abs/2312.04123), [2312.16964](https://arxiv.org/abs/2312.16964), [2412.21134](https://arxiv.org/abs/2412.21134), [2312.11390](https://arxiv.org/abs/2312.11390), [2312.04487](https://arxiv.org/abs/2312.04487) | 322.08 / 10.45 / 311.58 |
| BM25 | [2312.04235](https://arxiv.org/abs/2312.04235), [2412.15122](https://arxiv.org/abs/2412.15122), [2312.13178](https://arxiv.org/abs/2312.13178), [2312.17626](https://arxiv.org/abs/2312.17626), [2412.18008](https://arxiv.org/abs/2412.18008) | [2312.05505](https://arxiv.org/abs/2312.05505), [2412.20490](https://arxiv.org/abs/2412.20490), [2412.18001](https://arxiv.org/abs/2412.18001), [2412.20995](https://arxiv.org/abs/2412.20995), [2412.21134](https://arxiv.org/abs/2412.21134) | 15.05 / 15.05 / — |

**Hindi.** बड़े ग्राफ़ में सबसे छोटे रास्ते खोजने के लिए कौन से कुशल एल्गोरिदम हैं?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2412.15122](https://arxiv.org/abs/2412.15122), [2312.04235](https://arxiv.org/abs/2312.04235), [2312.05505](https://arxiv.org/abs/2312.05505), [2412.10287](https://arxiv.org/abs/2412.10287), [2312.11390](https://arxiv.org/abs/2312.11390) | [2312.04487](https://arxiv.org/abs/2312.04487), [2312.04123](https://arxiv.org/abs/2312.04123), [2312.16964](https://arxiv.org/abs/2312.16964), [2412.18008](https://arxiv.org/abs/2412.18008), [2412.21134](https://arxiv.org/abs/2412.21134) | 339.85 / 11.80 / 327.99 |
| BM25 | — | — | 2.84 / 2.84 / — |

**Hinglish.** Large graphs mein shortest paths nikalne ke liye kaun se efficient algorithms hain?

| Mode | Ranks 1–5 | Ranks 6–10 | Service / local / embedding ms |
| --- | --- | --- | ---: |
| Semantic | [2412.15122](https://arxiv.org/abs/2412.15122), [2312.04235](https://arxiv.org/abs/2312.04235), [2312.05505](https://arxiv.org/abs/2312.05505), [2412.10287](https://arxiv.org/abs/2412.10287), [2412.18008](https://arxiv.org/abs/2412.18008) | [2312.04487](https://arxiv.org/abs/2312.04487), [2312.04123](https://arxiv.org/abs/2312.04123), [2312.16964](https://arxiv.org/abs/2312.16964), [2312.11390](https://arxiv.org/abs/2312.11390), [2312.07644](https://arxiv.org/abs/2312.07644) | 382.94 / 12.39 / 370.50 |
| BM25 | [2312.04235](https://arxiv.org/abs/2312.04235), [2412.15122](https://arxiv.org/abs/2412.15122), [2312.13178](https://arxiv.org/abs/2312.13178), [2412.18008](https://arxiv.org/abs/2412.18008), [2312.05505](https://arxiv.org/abs/2312.05505) | [2412.20490](https://arxiv.org/abs/2412.20490), [2412.20995](https://arxiv.org/abs/2412.20995), [2312.15614](https://arxiv.org/abs/2312.15614), [2412.21134](https://arxiv.org/abs/2412.21134), [2312.15223](https://arxiv.org/abs/2312.15223) | 69.36 / 69.36 / — |

## Reproduce

Use the verified matching catalog and index, keep query caching disabled, and issue a semantic and keyword \`POST /api/search\` request for each entry in the query set. Use \`top_k: 10\`, \`sort: relevance\`, and no filters. Compute intersections using \`paper.external_id\` and take the first five ranked IDs for K=5. Provider latency and future arXiv samples can differ.
