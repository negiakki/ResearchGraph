# ResearchGraph demo

Allow about **2 minutes 35 seconds**. Start the local API and frontend. Check Library shows 1,000 papers and the graph opens from a paper before recording. Confirm BharatGen availability shortly before the presentation.

| Time | What to show and say |
| --- | --- |
| 0:00–0:20 | Open Discover. “A student may know what they want to learn but describe it in different words or a different language from the paper. ResearchGraph helps them find and explore Computer Science literature.” |
| 0:20–0:43 | Search **How can machine learning models learn from limited labelled data?** in Semantic mode. Open a result. “BharatGen Param 2 embeds the query and stored titles and abstracts in the same space. We rank by cosine and link to the original arXiv paper.” |
| 0:43–1:08 | Search **कम लेबल वाले डेटा से मशीन लर्निंग मॉडल कैसे सीख सकते हैं?** and **Kam labelled data se machine learning model kaise train karein?** “These express the same need in Hindi and Hinglish. Here are the results this run returned.” Mention any agreement you can see. |
| 1:08–1:40 | Open **Explore research landscape**, hover a node, and select a community. Open a paper neighbourhood. “Nodes are papers. Edges measure embedding similarity. Citation links would require separate source data. Paper neighbourhoods reuse stored vectors.” |
| 1:40–2:12 | Open Benchmark and compare the English query. Point to both ranked lists and their timings. “BM25 matches terms while BharatGen retrieves by embedding similarity. The scores use different scales.” |
| 2:12–2:35 | “We indexed 1,000 Computer Science papers, all from December 2023 or 2024. An AI-assisted abstract review found 16 of 30 English semantic results relevant, for 53.33% Precision@5. Independent expert review and matched BM25 judgments are follow-up work. Live semantic queries require BharatGen.” |

## Backup when BharatGen is unavailable

1. Say “Live semantic requests are unavailable.” Show the unavailable state only if it appears or describe the result of the latest real probe.
2. Select the explicit keyword option. Run the English query in BM25 mode and open a paper in Library. If the matching retained index is permitted and available, show a live paper neighbourhood.
3. Use the README landscape screenshot and [recorded Phase 5 results](PHASE5_RESULTS.md) to explain the English, Hindi, and Hinglish workflow. Label these as previously captured or measured evidence. The comparison times describe the recorded run.
4. If the retained index is unavailable, present the recorded graph screenshot and demonstrate the live Library and BM25 search.
