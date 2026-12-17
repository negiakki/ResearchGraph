# Retrieval evaluation

Phase 1 has no corpus, provider integration or retrieval implementation. Relevance judgments and measured results are pending.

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
