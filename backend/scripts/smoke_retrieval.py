import argparse
import asyncio
import sqlite3
from contextlib import closing

import httpx

from app.core.config import Settings
from app.services.embeddings.bharatgen import DIMENSION, BharatGenProvider, EmbeddingError
from app.services.embeddings.index import Index, input_hash, paper_input

SMOKE_QUERIES = {
    "English ML": "Methods for training deep neural networks with limited labeled data.",
    "Hindi ML": "कम लेबल वाले डेटा से गहरे न्यूरल नेटवर्क को प्रशिक्षित करने के तरीके।",
    "Robotics": "Vision-based robot manipulation and grasp planning for unfamiliar objects.",
    "Cybersecurity": "Defenses against phishing emails and malicious links.",
}


def index_catalog(db: sqlite3.Connection, index: Index) -> dict[int, tuple[str, str, str]]:
    catalog = {
        paper_id: (title, abstract, category, url)
        for paper_id, title, abstract, category, url in db.execute(
            "SELECT id, title, abstract, primary_category, original_url FROM papers"
        )
    }
    entries = {}
    for paper_id, digest in zip(index.paper_ids, index.input_hashes, strict=True):
        paper = catalog.get(int(paper_id))
        if paper is None or input_hash(paper_input(paper[0], paper[1])) != digest:
            raise ValueError("Vector index and SQLite corpus disagree. Re-run indexing.")
        title, _, category, url = paper
        entries[int(paper_id)] = (title, category, url)
    return entries


async def run(settings: Settings, queries: dict[str, str]) -> None:
    index = Index.load(settings.vector_index_path)
    with closing(sqlite3.connect(settings.database_path)) as db:
        catalog = index_catalog(db, index)
    async with httpx.AsyncClient() as client:
        provider = BharatGenProvider(settings, client)
        if index.model_id != provider.model_id or index.dimension != DIMENSION:
            raise ValueError("Vector index does not match the configured model")
        vectors = await provider.embed_batch(list(queries.values()))
    for (label, query), vector in zip(queries.items(), vectors, strict=True):
        print(f"\n{label}: {query}", flush=True)
        for rank, (paper_id, score) in enumerate(index.search(vector), start=1):
            title, category, url = catalog[paper_id]
            print(f"{rank}. {score:.6f} | {category} | {title} | {url}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify retrieval with real query embeddings")
    parser.add_argument("--query", help="Run a single custom query instead of the four smoke queries")
    args = parser.parse_args()
    try:
        asyncio.run(run(Settings(), {"Query": args.query} if args.query is not None else SMOKE_QUERIES))
    except (EmbeddingError, ValueError, OSError, KeyError, sqlite3.Error) as error:
        print(f"Retrieval stopped: {error}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
