# Retrieval evaluation

Phase 2 records live model probes and qualitative smoke retrieval. Formal relevance judgments, baseline comparisons and retrieval metrics are pending.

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
