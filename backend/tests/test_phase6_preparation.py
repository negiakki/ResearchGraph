import sqlite3
from contextlib import closing
from datetime import date

import numpy as np
import pytest

from app.db.database import initialize_database
from app.services.embeddings.bharatgen import DIMENSION, MODEL_ID
from app.services.embeddings.index import Index, input_hash, paper_input
from app.services.ingestion.arxiv import CATEGORIES, Paper, ingest_category, store_papers
from app.services.ingestion.phase6 import Stratum, month_quotas, plan
from scripts import phase6_corpus
from scripts.phase6_evaluate import pool_candidates


def paper(arxiv_id, title, category, published):
    return Paper(arxiv_id, title, "Abstract", ("Author",), category, (), published, None,
                 f"https://arxiv.org/abs/{arxiv_id}")


def test_phase6_quotas_are_balanced_and_monotone():
    pilot = plan("pilot")
    full = month_quotas(plan("full"))
    assert len(pilot) == len(full) == 168
    assert {item.first.year for item in pilot} == set(range(2020, 2027))
    assert not any(item.first.month == 12 and item.first.year in {2023, 2024, 2026} for item in pilot)
    assert {item.first.month for item in pilot} == set(range(1, 13))
    for category in CATEGORIES:
        assert sum(item.quota for item in pilot if item.category == category) == 125
        assert sum(count for (name, _), count in full.items() if name == category) == 1125
    assert all(pilot_quota <= full[key] for key, pilot_quota in month_quotas(pilot).items())


def test_additive_ingestion_reuses_window_and_skips_prior_id_even_in_new_category(tmp_path):
    path = tmp_path / "dev.sqlite3"
    initialize_database(path)
    with closing(sqlite3.connect(path)) as db:
        original = paper("2312.01000", "Submitted title", "cs.AI", "2023-12-01T00:00:00Z")
        store_papers(db, [original])
        moved = paper(original.external_id, "Revised metadata", "cs.LG", "2020-01-01T00:00:00Z")
        added = paper("2001.01001", "New title", "cs.LG", "2020-01-02T00:00:00Z")

        class Feed:
            calls = 0

            def page(self, query, offset):
                self.calls += 1
                assert "cat:cs.LG" in query and offset == 0
                return [moved, added], 2

        feed = Feed()
        window = (date(2020, 1, 1), date(2020, 1, 31))
        for _ in range(2):
            assert ingest_category(db, feed, "cs.LG", 1, *window, preserve_existing=True) == 1
        assert feed.calls == 1
        store_papers(db, [moved], preserve_existing=True)
        assert db.execute("SELECT title FROM papers ORDER BY id").fetchall() == [
            ("Submitted title",), ("New title",),
        ]


def test_relevance_pool_deduplicates_by_query_and_canonical_id():
    a = {"arxiv_id": "2001.01001", "title": "First"}
    b = {"arxiv_id": "2001.01002", "title": "Second"}
    runs = [
        {"query_id": "a", "mode": "keyword", "results": [a, b]},
        {"query_id": "a", "mode": "semantic", "results": [b, a]},
        {"query_id": "b", "mode": "keyword", "results": [a]},
    ]
    queries = {"a": "Question A", "b": "Question B"}
    abstracts = {p["arxiv_id"]: p["title"] + " abstract" for p in (a, b)}
    pool = list(pool_candidates(runs, queries, abstracts))
    assert pool == list(pool_candidates(list(reversed(runs)), queries, abstracts))
    assert {(r["query_id"], r["arxiv_id"]) for r in pool} == {
        ("a", a["arxiv_id"]), ("a", b["arxiv_id"]), ("b", a["arxiv_id"]),
    }
    assert all(not r["relevance"] and "rank" not in r and "mode" not in r for r in pool)


def test_pilot_verification_matches_numpy_rows_to_sqlite_checkpoints(tmp_path, monkeypatch):
    folder = tmp_path / "dev"
    db_path = folder / "papers.sqlite3"
    initialize_database(db_path)
    marker = folder / "pilot-validated.json"
    rows = [
        paper("2312.01000", "Submitted", "cs.AI", "2023-12-01T00:00:00Z"),
        paper("2001.01001", "Addition", "cs.AI", "2020-01-02T00:00:00Z"),
    ]
    vectors = np.eye(2, DIMENSION, dtype=np.float32)
    hashes = [input_hash(paper_input(row.title, row.abstract)) for row in rows]
    dates = ["2026-12-01T00:00:00Z"] * 2
    Index(MODEL_ID, DIMENSION, np.array([1, 2]), vectors, np.array(hashes), np.array(dates)).save(
        folder / "vector-index.npz"
    )
    with closing(sqlite3.connect(db_path)) as db, db:
        store_papers(db, rows)
        db.execute("INSERT INTO embedding_index_config VALUES (1, ?, ?)", (MODEL_ID, DIMENSION))
        db.executemany("INSERT INTO paper_embeddings VALUES (?, ?, ?, ?)", [
            (i + 1, hashes[i], vector.tobytes(), dates[i]) for i, vector in enumerate(vectors)
        ])

    monkeypatch.setattr(phase6_corpus, "DEVELOPMENT", folder)
    monkeypatch.setattr(phase6_corpus, "PILOT_VALIDATED", marker)
    monkeypatch.setattr(phase6_corpus, "verify_clone", lambda _: {1})
    monkeypatch.setattr(phase6_corpus, "STAGE_TOTALS", {"pilot": 2})
    monkeypatch.setattr(phase6_corpus, "plan", lambda _: [
        Stratum("cs.AI", date(2020, 1, 1), date(2020, 1, 31), 1)
    ])
    phase6_corpus.validate_stage("pilot")
    assert marker.exists()
    with closing(sqlite3.connect(db_path)) as db, db:
        db.execute("UPDATE paper_embeddings SET vector = ? WHERE paper_id = 2", (vectors[0].tobytes(),))
    with pytest.raises(ValueError, match="exported vector differ"):
        phase6_corpus.validate_stage("pilot")
