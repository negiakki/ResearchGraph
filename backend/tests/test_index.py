import asyncio
import sqlite3
from contextlib import closing
from dataclasses import replace

import numpy as np
import pytest

from app.db.database import initialize_database
from app.services.embeddings.index import Index, index_corpus, normalized_vector
from scripts.smoke_retrieval import index_catalog


@pytest.mark.parametrize("vector", [[1], [1, float("nan")], [float("inf"), 0], [0, 0], ["1", "0"]])
def test_rejects_invalid_vectors(vector):
    with pytest.raises(ValueError):
        normalized_vector(vector, 2)


def example_index():
    return Index(
        "unit-test-model", 2, np.array([4, 7], dtype=np.int64),
        np.array([[1, 0], [0, 1]], dtype=np.float32),
        np.array(["a" * 64, "b" * 64]),
        np.array(["2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"]),
    )


def test_persistent_index_preserves_row_mapping_and_cosine(tmp_path):
    path = tmp_path / "index.npz"
    example_index().save(path)
    result = Index.load(path)
    assert result.model_id == "unit-test-model"
    assert result.search([3, 4]) == [(7, pytest.approx(0.8)), (4, pytest.approx(0.6))]


@pytest.mark.parametrize("ids", [[4], [4, 4], [7, 4]])
def test_rejects_mismatched_or_duplicate_ids(ids):
    with pytest.raises(ValueError):
        replace(example_index(), paper_ids=np.array(ids, dtype=np.int64)).validate()


class FakeProvider:
    model_id = "unit-test-model"

    def __init__(self, interrupt=False):
        self.requests = []
        self.interrupt = interrupt

    async def embed_batch(self, texts):
        if self.interrupt and self.requests:
            raise asyncio.CancelledError
        self.requests.extend(texts)
        return [[0.0, 1.0] if "changed" in text else [1.0, 0.0] for text in texts]


def test_interrupt_exports_checkpoint_and_resume_embeds_only_missing_or_changed(tmp_path):
    path = tmp_path / "corpus.db"
    index_path = tmp_path / "index.npz"
    initialize_database(path)

    with closing(sqlite3.connect(path)) as db:
        with db:
            db.executemany(
                """
                INSERT INTO papers (source, external_id, title, abstract, authors_json,
                    primary_category, published_at, original_url)
                VALUES ('fixture', ?, ?, 'Test abstract', '[]', 'cs.AI',
                    '2026-01-01', 'https://example.invalid')
                """,
                [("one", "Paper one"), ("two", "Paper two"), ("three", "Paper three")],
            )

        def index(provider, dimension=2):
            return asyncio.run(index_corpus(
                db, index_path, provider, dimension, concurrency=1, batch_size=1,
                progress=lambda _: None, on_failure=lambda *_: None,
            ))

        first_run = FakeProvider(interrupt=True)
        with pytest.raises(asyncio.CancelledError):
            index(first_run)
        assert Index.load(index_path).paper_ids.tolist() == [1]

        second_run = FakeProvider()
        assert index(second_run).indexed == 3
        assert len(second_run.requests) == 2
        assert len(index_catalog(db, Index.load(index_path))) == 3

        with db:
            db.execute("UPDATE papers SET title = 'Paper two changed' WHERE id = 2")
        with pytest.raises(ValueError, match="disagree"):
            index_catalog(db, Index.load(index_path))
        third_run = FakeProvider()
        assert index(third_run).indexed == 3
        assert len(third_run.requests) == 1
        assert Index.load(index_path).search([0, 1], limit=1) == [(2, 1.0)]
        assert index(FakeProvider()).processed == 0

        with pytest.raises(ValueError, match="different model or vector dimension"):
            index(FakeProvider(), dimension=3)
        other = FakeProvider()
        other.model_id = "other-model"
        with pytest.raises(ValueError, match="different model or vector dimension"):
            index(other)
