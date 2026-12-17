import asyncio
import sqlite3
from contextlib import closing
from pathlib import Path
from time import perf_counter

import numpy as np
from numpy.typing import NDArray

from app.services.embeddings.bharatgen import DIMENSION, MODEL_ID
from app.services.embeddings.index import input_hash, normalized_vector
from app.services.embeddings.provider import EmbeddingError, EmbeddingProvider

MAX_ENTRIES = 1000


class QueryCache:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS query_embeddings (
                    model_id TEXT NOT NULL, query_hash TEXT NOT NULL,
                    dimension INTEGER NOT NULL, vector BLOB NOT NULL,
                    stored_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
                    PRIMARY KEY(model_id, query_hash)
                )
            """)

    def get(self, digest: str) -> NDArray[np.float32] | None:
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute(
                "SELECT dimension, vector FROM query_embeddings WHERE model_id = ? AND query_hash = ?",
                (MODEL_ID, digest),
            ).fetchone()
        if row is None or row[0] != DIMENSION or not isinstance(row[1], bytes) or len(row[1]) != DIMENSION * 4:
            return None
        try:
            return normalized_vector(np.frombuffer(row[1], dtype="<f4"), DIMENSION)
        except ValueError:
            return None

    def put(self, digest: str, vector: NDArray[np.float32]) -> None:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                """INSERT OR REPLACE INTO query_embeddings (model_id, query_hash, dimension, vector)
                VALUES (?, ?, ?, ?)""",
                (MODEL_ID, digest, DIMENSION, vector.astype("<f4").tobytes()),
            )
            db.execute(
                """DELETE FROM query_embeddings WHERE rowid IN (
                    SELECT rowid FROM query_embeddings ORDER BY stored_at DESC, rowid DESC
                    LIMIT -1 OFFSET ?
                )""",
                (MAX_ENTRIES,),
            )


class SearchUnavailable(RuntimeError):
    pass


class QueryEmbeddings:
    def __init__(self, provider: EmbeddingProvider | None, cache: QueryCache | None,
                 *, model_id: str = MODEL_ID, dimension: int = DIMENSION, embedding_space: str = "") -> None:
        self.provider = provider
        self.cache = cache if not embedding_space else None
        self.model_id = model_id
        self.dimension = dimension
        self.embedding_space = embedding_space
        self._locks = tuple(asyncio.Lock() for _ in range(64))

    async def get(self, query: str) -> tuple[NDArray[np.float32], bool, float]:
        digest = input_hash(query)
        if self.cache is None:
            vector, elapsed = await self._embed(query)
            return vector, False, elapsed

        async with self._locks[int(digest[:2], 16) % len(self._locks)]:
            try:
                cached = await asyncio.to_thread(self.cache.get, digest)
            except sqlite3.Error:
                cached = None
            if cached is not None:
                return cached, True, 0.0
            vector, elapsed = await self._embed(query)
            try:
                await asyncio.to_thread(self.cache.put, digest, vector)
            except sqlite3.Error:
                # A local cache failure must not discard a successful remote response.
                pass
            return vector, False, elapsed

    async def _embed(self, query: str) -> tuple[NDArray[np.float32], float]:
        label = "Local" if self.embedding_space else "BharatGen"
        if (self.provider is None or self.provider.model_id != self.model_id
                or getattr(self.provider, "metadata", "") != self.embedding_space):
            raise SearchUnavailable(f"{label} query embedding is unavailable")
        start = perf_counter()
        try:
            raw = await self.provider.embed(query)
            vector = normalized_vector(raw, self.dimension)
        except (EmbeddingError, ValueError):
            raise SearchUnavailable(f"{label} query embedding is unavailable") from None
        return vector, (perf_counter() - start) * 1000
