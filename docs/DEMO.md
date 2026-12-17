# ResearchGraph demonstration

Start FastAPI and the Next.js workspace using the [README commands](../README.md). Open the workspace at `http://127.0.0.1:3000`. Check that the sidebar reports backend connectivity.

1. Search Discover in semantic mode using “Methods for training deep neural networks with limited labeled data.” Open the first paper's details and show its original abstract, source link and cosine-ranked related papers.
2. Search “कम लेबल वाले डेटा से गहरे न्यूरल नेटवर्क को प्रशिक्षित करने के तरीके।” Open **Explore research landscape** from the results. Use the community inspector, then select a paper in the canvas or the accessible Papers list.
3. Open **Explore neighbourhood** from the paper details. Pan, zoom, fit and reset the graph. Point to the semantic similarity legend. Use **Back to landscape** to return to the previous search context.
4. Open Library. Filter to cs.RO and publication year 2024. Navigate to the next page, open a paper and inspect its related papers.
5. Open Benchmark and compare the English query. Show both ranked lists and their measured latency. Explain the score units independently and reserve accuracy claims for the human-judged evaluation phase.

If BharatGen is unavailable, use the explicit keyword action in Discover and continue the demo through Library and paper neighbourhoods. Those graph views depend on access to the retained local paper index. The query cache stays disabled unless retention is permitted.

Phase 4 browser captures are stored locally in `backend/data/phase4-screenshots/`. They depict actual local API data.

The production browser check on December 17, 2026 returned a 24-node Hindi search landscape with 48 semantic edges and five communities. Its selected paper neighbourhood returned 24 nodes, 56 edges and four communities. Benchmark returned eight papers per method in one English check, with 448 ms for semantic retrieval and 23 ms for BM25. These times are individual observations.
