import argparse
import asyncio
import logging
import sqlite3
from contextlib import closing

import httpx

from app.core.config import Settings
from app.db.database import initialize_database
from app.services.embeddings.bharatgen import DIMENSION, BharatGenProvider, EmbeddingError
from app.services.embeddings.index import IndexingStats, index_corpus


def show_progress(stats: IndexingStats) -> None:
    rate = (stats.processed - stats.failed) / stats.elapsed if stats.elapsed else 0
    print(
        f"Total {stats.total} | indexed {stats.indexed} | failed {stats.failed} | "
        f"elapsed {stats.elapsed:.1f}s | new vectors/s {rate:.2f}",
        flush=True,
    )


async def run(settings: Settings) -> int:
    if settings.database_path == settings.vector_index_path:
        raise ValueError("Database and vector index must use different paths")
    initialize_database(settings.database_path)
    async with httpx.AsyncClient() as client:
        provider = BharatGenProvider(settings, client)
        with closing(sqlite3.connect(settings.database_path, timeout=30)) as db:
            db.execute("PRAGMA foreign_keys = ON")
            stats = await index_corpus(
                db, settings.vector_index_path, provider, DIMENSION,
                concurrency=settings.bharatgen_concurrency,
                batch_size=settings.bharatgen_batch_size,
                progress=show_progress,
                on_failure=lambda paper, reason: print(f"Paper {paper}: {reason}", flush=True),
            )
    show_progress(stats)
    if stats.indexed:
        print(f"Index size: {settings.vector_index_path.stat().st_size:,} bytes", flush=True)
    return int(not stats.total or stats.indexed != stats.total)


def main() -> int:
    argparse.ArgumentParser(description="Generate or resume the BharatGen vector index").parse_args()
    logging.basicConfig(level=logging.WARNING)
    try:
        return asyncio.run(run(Settings()))
    except (EmbeddingError, ValueError, OSError, sqlite3.Error) as error:
        print(f"Indexing stopped: {error}", flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
