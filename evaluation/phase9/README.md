# Phase 09 preliminary relevance review

Before assigning grades, select three English case studies: learning robot manipulation from human demonstrations, low-resource machine translation, and the held-out need on flaky tests in continuous integration. Pool each ranker's top five on the same 10,000-paper snapshot. Deduplicate by information need and canonical arXiv ID. Review only the query, title and abstract, ordered by paper ID with ranker, score and position hidden. This purposive sample is for diagnosis.

| Grade | Rule |
| --- | --- |
| 2 | The abstract directly addresses the stated task or describes a substantially useful method for it. |
| 1 | The abstract covers an adjacent task or provides a potentially useful component with a material scope mismatch. |
| 0 | The available evidence describes a different task with little direct use for the stated need. |
| Blank | No judgment was made. |

The grades are AI-assisted title-and-abstract judgments with independent human and developer review pending. Prior BharatGen grades used a different, binary rubric. Keep them in the original evaluation and do not transfer them into this sample.

Precision@5 uses grade 2 as relevant and divides by five for each query. MRR@5 averages reciprocal rank of the first grade 2 within the top five, using zero if none occurs in a fully judged list. A truly empty rank contributes no retrieved item. An unjudged retrieved item remains unknown. The five-slot metrics exclude any query returned with an unjudged item in the top five. Precision@10 and MRR@10 use the same definitions with a ten-rank cutoff. nDCG@10 divides the summed graded gains `(2^grade − 1) / log2(rank + 1)` by the ideal ordering of the judged pool. Rank-ten results are pending.
