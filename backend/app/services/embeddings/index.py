import asyncio
import hashlib
import sqlite3
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from app.core.files import atomic_write
from app.services.embeddings.provider import Embedding, EmbeddingError, EmbeddingProvider


def normalized_vector(vector: Embedding | NDArray, dimension: int) -> NDArray[np.float32]:
    try:
        raw = np.asarray(vector)
        if raw.shape != (dimension,) or raw.dtype.kind not in "iuf":
            raise ValueError("Vector has the wrong shape or numeric type")
        wide = raw.astype(np.float64)
    except (TypeError, OverflowError):
        raise ValueError("Invalid numeric vector") from None
    if not np.isfinite(wide).all():
        raise ValueError("Vector contains non-finite values")
    scale = float(np.max(np.abs(wide)))
    if scale == 0:
        raise ValueError("Vector has zero norm")
    scaled = wide / scale
    return (scaled / np.linalg.norm(scaled)).astype(np.float32)


@dataclass(frozen=True)
class Index:
    model_id: str
    dimension: int
    paper_ids: NDArray[np.int64]
    vectors: NDArray[np.float32]
    input_hashes: NDArray[np.str_]
    indexed_at: NDArray[np.str_]
    embedding_space: str = ""

    @property
    def corpus_version(self) -> str:
        return input_hash("".join(
            f"{paper_id}:{digest}\n"
            for paper_id, digest in zip(self.paper_ids, self.input_hashes, strict=True)
        ))

    def validate(self) -> None:
        if not isinstance(self.model_id, str) or not self.model_id:
            raise ValueError("Index must record a model ID")
        if type(self.dimension) is not int or self.dimension <= 0 or not self.paper_ids.size:
            raise ValueError("Index must have model metadata and at least one vector")
        size = self.paper_ids.size
        if (
            self.paper_ids.dtype != np.int64
            or self.paper_ids.shape != (size,)
            or np.any(self.paper_ids <= 0)
            or np.any(self.paper_ids[1:] <= self.paper_ids[:-1])
        ):
            raise ValueError("Index paper IDs must be positive, unique and sorted")
        if self.vectors.shape != (size, self.dimension) or self.vectors.dtype != np.float32:
            raise ValueError("Index vectors do not match the paper IDs and dimension")
        for values in (self.input_hashes, self.indexed_at):
            if values.shape != (size,) or values.dtype.kind != "U":
                raise ValueError("Index row metadata does not match the paper IDs")
        if np.any(np.char.str_len(self.input_hashes) != 64):
            raise ValueError("Index contains invalid input hashes")
        if not np.isfinite(self.vectors).all() or not np.allclose(
            np.linalg.norm(self.vectors, axis=1), 1, rtol=1e-5, atol=1e-5
        ):
            raise ValueError("Index vectors must be finite unit vectors")

    def search(self, query: Embedding, limit: int = 5) -> list[tuple[int, float]]:
        scores = np.clip(self.vectors @ normalized_vector(query, self.dimension), -1, 1)
        order = np.argsort(-scores, kind="stable")[:limit]
        return [(int(self.paper_ids[position]), float(scores[position])) for position in order]

    def validate_mapping(self, catalog: Mapping[int, tuple[str, str]]) -> None:
        for paper_id, digest in zip(self.paper_ids, self.input_hashes, strict=True):
            paper = catalog.get(int(paper_id))
            if paper is None or input_hash(paper_input(*paper)) != digest:
                raise ValueError("Vector index and SQLite corpus disagree. Re-run indexing.")

    def save(self, path: Path) -> None:
        self.validate()
        atomic_write(
            path,
            lambda file: np.savez(
                file, version=2 if self.embedding_space else 1,
                model_id=self.model_id, dimension=self.dimension,
                paper_ids=self.paper_ids, vectors=self.vectors,
                input_hashes=self.input_hashes, indexed_at=self.indexed_at,
                **({"embedding_space": self.embedding_space, "corpus_version": self.corpus_version}
                   if self.embedding_space else {}),
            ),
        )

    @classmethod
    def load(cls, path: Path) -> "Index":
        with np.load(path, allow_pickle=False) as data:
            version = data["version"].item()
            if version not in (1, 2):
                raise ValueError("Unsupported vector index format")
            index = cls(
                data["model_id"].item(), data["dimension"].item(), data["paper_ids"],
                data["vectors"], data["input_hashes"], data["indexed_at"],
                data["embedding_space"].item() if version == 2 else "",
            )
            index.validate()
            if version == 2 and (not index.embedding_space or data["corpus_version"].item() != index.corpus_version):
                raise ValueError("Index corpus version or embedding space is invalid")
        return index


def paper_input(title: str, abstract: str) -> str:
    return f"Title: {title}\n\nAbstract: {abstract}"


def input_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Candidate:
    paper_id: int
    text: str
    digest: str

    @classmethod
    def from_paper(cls, paper_id: int, title: str, abstract: str) -> "Candidate":
        text = paper_input(title, abstract)
        return cls(paper_id, text, input_hash(text))


def _check_model(db: sqlite3.Connection, model: str, dimension: int) -> None:
    existing = db.execute("SELECT model_id, dimension FROM embedding_index_config").fetchone()
    if existing is not None and tuple(existing) != (model, dimension):
        raise ValueError("Database contains a different model or vector dimension")


def _save_window(
    db: sqlite3.Connection, model: str, dimension: int,
    rows: list[tuple[int, str, bytes]],
) -> int:
    if not rows:
        return 0
    with db:
        db.execute(
            """INSERT INTO embedding_index_config (id, model_id, dimension)
            VALUES (1, ?, ?) ON CONFLICT (id) DO NOTHING""",
            (model, dimension),
        )
        _check_model(db, model, dimension)
        current_rows = []
        for paper_id, digest, vector in rows:
            paper = db.execute("SELECT title, abstract FROM papers WHERE id = ?", (paper_id,)).fetchone()
            if paper is not None and input_hash(paper_input(*paper)) == digest:
                current_rows.append((paper_id, digest, vector))
        db.executemany(
            """
            INSERT INTO paper_embeddings (paper_id, input_hash, vector)
            VALUES (?, ?, ?)
            ON CONFLICT (paper_id) DO UPDATE SET
                input_hash = excluded.input_hash, vector = excluded.vector,
                indexed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
            WHERE paper_embeddings.input_hash != excluded.input_hash
            """,
            current_rows,
        )
    return len(current_rows)


def export_index(db: sqlite3.Connection, path: Path, model: str, dimension: int, embedding_space: str = "") -> int:
    # Serialize exports and checkpoint writes against this SQLite database.
    with db:
        db.execute("BEGIN IMMEDIATE")
        _check_model(db, model, dimension)
        rows = [
            (paper_id, digest, vector, indexed_at)
            for paper_id, title, abstract, digest, vector, indexed_at in db.execute(
                """
                SELECT p.id, p.title, p.abstract, e.input_hash, e.vector, e.indexed_at
                FROM paper_embeddings e JOIN papers p ON p.id = e.paper_id
                ORDER BY p.id
                """
            )
            if digest == input_hash(paper_input(title, abstract))
        ]
        if not rows:
            return 0
        ids, hashes, vectors, dates = zip(*rows, strict=True)
        index = Index(
            model, dimension, np.array(ids, dtype=np.int64),
            np.stack([np.frombuffer(vector, dtype="<f4") for vector in vectors]).astype(np.float32),
            np.array(hashes), np.array(dates), embedding_space,
        )
        index.save(path)
    return len(rows)


@dataclass(frozen=True)
class IndexingStats:
    total: int
    processed: int
    failed: int
    indexed: int
    elapsed: float


async def index_corpus(
    db: sqlite3.Connection,
    path: Path,
    provider: EmbeddingProvider,
    dimension: int,
    *,
    concurrency: int,
    batch_size: int,
    progress: Callable[[IndexingStats], None],
    on_failure: Callable[[int, str], None],
    embedding_space: str = "",
) -> IndexingStats:
    started = time.monotonic()
    _check_model(db, provider.model_id, dimension)
    pending = []
    total = 0
    for paper_id, title, abstract, previous in db.execute(
        """
        SELECT p.id, p.title, p.abstract, e.input_hash
        FROM papers p LEFT JOIN paper_embeddings e ON e.paper_id = p.id ORDER BY p.id
        """
    ):
        candidate = Candidate.from_paper(paper_id, title, abstract)
        total += 1
        if candidate.digest != previous:
            pending.append(candidate)
    indexed = total - len(pending)
    processed = failed = 0

    async def fetch(batch: list[Candidate]) -> list[Embedding | EmbeddingError]:
        try:
            vectors = await provider.embed_batch([paper.text for paper in batch])
            if len(vectors) != len(batch):
                raise EmbeddingError("Embedding count does not match request")
            return list(vectors)
        except EmbeddingError as error:
            if len(batch) > 1 and error.status_code in (400, 413, 422):
                return [item for candidate in batch for item in await fetch([candidate])]
            return [error] * len(batch)

    def report() -> IndexingStats:
        return IndexingStats(total, processed, failed, indexed, time.monotonic() - started)

    progress(report())
    try:
        window_size = concurrency * batch_size
        for start in range(0, len(pending), window_size):
            window = pending[start : start + window_size]
            batches = [window[i : i + batch_size] for i in range(0, len(window), batch_size)]
            groups = await asyncio.gather(*(fetch(batch) for batch in batches))
            valid = []
            stop = False
            for candidate, vector in zip(window, [item for group in groups for item in group], strict=True):
                processed += 1
                try:
                    if isinstance(vector, EmbeddingError):
                        stop |= vector.status_code in (401, 403, 429)
                        raise vector
                    values = normalized_vector(vector, dimension)
                except (EmbeddingError, ValueError) as error:
                    failed += 1
                    on_failure(candidate.paper_id, str(error))
                else:
                    valid.append((candidate.paper_id, candidate.digest, values.astype("<f4").tobytes()))
            indexed += _save_window(db, provider.model_id, dimension, valid)
            progress(report())
            if stop or (
                not valid
                and all(isinstance(item, EmbeddingError) and item.status_code in (None, 500, 502, 503, 504)
                        for group in groups for item in group)
            ):
                break
    finally:
        indexed = export_index(db, path, provider.model_id, dimension, embedding_space)
    return report()
