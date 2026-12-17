# Embeddathon evaluation

## Included evidence

| File | Contents |
| --- | --- |
| [queries.jsonl](queries.jsonl) | All 18 actual queries, covering six information needs in English, Hindi, and Hinglish |
| [product_outputs.jsonl](product_outputs.jsonl) | 36 observed runs, one semantic and one BM25 per query. Results preserve the rank, arXiv ID, title, and source link for up to ten papers, plus measured latency. The first five records are the top five. An empty list is the actual response. |
| [Phase 5 report](../docs/PHASE5_RESULTS.md) | Top-5 and top-10 rankings, pairwise cross-language overlap, first-result agreement, and measured timing |
| [english_relevance_top5.csv](english_relevance_top5.csv) | Thirty actual semantic results with query, title, abstract, and blank relevance and notes fields |
| [precision_at_5.py](precision_at_5.py) | Standard-library scorer for completed judgments |

Phase 5 ran on December 17, 2026 against the 1,000-paper corpus with the query cache disabled. Semantic search returned results for all 18 queries. BM25 returned results for all English and Hinglish queries and none of the six Hindi queries. Semantic cross-language overlap averaged 3.94 of 5 and 8.06 of 10, with 12/18 identical top results. BM25 averaged 0.78 and 1.94, with 3/18 identical top results. Median backend service time was 351.92 ms for semantic and 21.00 ms for BM25.

Those figures measure agreement, coverage, and timing. **Retrieval accuracy is pending human judgment.** No precision, recall, MRR, or human labels are claimed for the recorded run.

## Complete the accuracy evaluation

1. Copy `english_relevance_top5.csv` and open the copy in a spreadsheet editor. Leave the query IDs, ranks, and paper IDs in place.
2. Read each query and paper title and abstract. Enter `1` when the paper directly addresses the stated information need, and `0` when it does not. Shared vocabulary or a broad topic alone is insufficient. Add a short rationale in `notes` where useful. Leave an unjudged row blank.
3. Save the copy as UTF-8 CSV and run this from the repository root.

```sh
python evaluation/precision_at_5.py path/to/completed-judgments.csv
```

The script reports per-query Precision@5 after all five labels are entered. It reports the macro average after all six English queries are complete. This sheet covers semantic retrieval for the six English queries. Comparisons against BM25 and other languages require separately judged sheets.

## Public sharing

The exports contain recorded rankings and timing measurements plus arXiv bibliographic metadata, including titles and abstracts. arXiv permits redistribution of descriptive API metadata under CC0. The exports exclude paper PDFs, credentials, databases, and both query and corpus embeddings. [arXiv API terms](https://info.arxiv.org/help/api/tou.html)
