# Embeddathon evaluation

## Post-submission local evaluation

From `backend`, run `python -m scripts.phase7_evaluate --stage seed` to compare local E5, BM25, and reciprocal rank fusion. Use `--stage pilot` or `--stage full` for a separately verified expanded corpus. The harness saves actual rankings, timing and agreement summaries, and a deduplicated, blinded top-five pool under the selected stage's ignored `evaluation/` directory. Judge each row from the title and abstract and leave uncertain results for adjudication. The reported bounds use only existing AI-assisted labels for shared results. New and held-out results require human judgments before reporting exact Precision@5. [Model and evaluation report](../docs/PHASE7.md)

The expanded-corpus pool combines top fives from semantic, BM25, and hybrid retrieval for all 18 original wordings and 24 held-out English queries. The sheet omits rank and retrieval mode. Join completed judgments to `rankings.jsonl` using the query ID and canonical arXiv ID to compare modes. The prior English BharatGen labels and outputs remain separate. [Expanded-corpus report](../docs/PHASE8.md)

## Included evidence

| File | Contents |
| --- | --- |
| [queries.jsonl](queries.jsonl) | All 18 actual queries, covering six information needs in English, Hindi, and Hinglish |
| [product_outputs.jsonl](product_outputs.jsonl) | 36 observed runs, one semantic and one BM25 per query. Results preserve the rank, arXiv ID, title, and source link for up to ten papers, plus measured latency. The first five records are the top five. An empty list is the actual response. |
| [Phase 5 report](../docs/PHASE5_RESULTS.md) | Precision@5 by English query, top-5 and top-10 rankings, cross-language overlap, first-result agreement, and measured timing |
| [english_relevance_top5.csv](english_relevance_top5.csv) | Thirty actual semantic results with query, title, abstract, and blank relevance and notes fields |
| [english_relevance_top5_completed.csv](english_relevance_top5_completed.csv) | Separate copy with the 30 supplied AI-assisted relevance labels |
| [precision_at_5.py](precision_at_5.py) | Standard-library scorer for completed judgments |

Phase 5 ran on December 17, 2026 against the 1,000-paper corpus with the query cache disabled. Semantic search returned results for all 18 queries. BM25 returned results for all English and Hinglish queries and none of the six Hindi queries. Semantic cross-language overlap averaged 3.94 of 5 and 8.06 of 10, with 12/18 identical top results. BM25 averaged 0.78 and 1.94, with 3/18 identical top results. Median backend service time was 351.92 ms for semantic and 21.00 ms for BM25.

Those figures measure agreement, coverage, and timing. The separate English semantic relevance evaluation yielded **16/30 relevant results and 53.33% macro Precision@5**. Equivalent BM25 relevance judgments were not collected.

## Judgment provenance and review

The project owner supplied labels from an AI-assisted assessment using titles and abstracts. Paper-level developer review is unconfirmed. Verification covered exact query, rank, and paper ID matching and scorer output. No independent expert assessment was conducted. A label of `1` means a paper directly addresses the question or provides a substantially useful method for answering it. A label of `0` means the paper is tangential or addresses a different research task. The original blank sheet is preserved for future judging.

## Reproduce Precision@5

```sh
python evaluation/precision_at_5.py evaluation/english_relevance_top5_completed.csv
```

The CLI rounds the macro score to `0.53`. The exact result is 16/30, rounded to **53.33%** as a percentage. Each query has five results, so the mean of its six per-query scores equals the overall fraction. The scorer also accepts a new UTF-8 CSV copied from the blank sheet.

## Public sharing

The exports contain recorded rankings and timing measurements plus arXiv bibliographic metadata, including titles and abstracts. arXiv permits redistribution of descriptive API metadata under CC0. The exports exclude paper PDFs, credentials, databases, and both query and corpus embeddings. [arXiv API terms](https://info.arxiv.org/help/api/tou.html)

## Post-submission held-out set

[Phase 6 queries](phase6/queries.jsonl) add 24 English information needs across eight CS areas. The submitted files above remain frozen. A local BM25 run captured up to ten papers per query. The depth-five review pool deduplicates canonical IDs per query and omits the ranking method, ranks and scores. It currently contains BM25 candidates. Relevance fields are blank. See [Phase 6](../docs/PHASE6.md#held-out-evaluation) for reproduction and the limits of the evidence.
