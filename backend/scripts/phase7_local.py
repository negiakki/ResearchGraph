"""Prepare, benchmark, and index model-isolated local ResearchGraph corpora."""

import argparse
import asyncio
import json
import os
import sqlite3
import sys
from collections import Counter
from contextlib import closing
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

import httpx
import numpy as np

from app.core.config import BACKEND_DIR, Settings
from app.db.database import initialize_database
from app.services.embeddings.bharatgen import EmbeddingError
from app.services.embeddings.index import Index, index_corpus, paper_input
from app.services.embeddings.local import MODELS, LocalModel, LocalProvider
from app.services.ingestion.arxiv import ArxivFeed, ingest_category
from app.services.ingestion.phase6 import STAGE_TOTALS, month_quotas, plan

DATA = BACKEND_DIR / "data"
SOURCE = DATA / "papers.sqlite3"
TOTALS = {"seed": 1000, **STAGE_TOTALS}
PREVIOUS = {"pilot": "seed", "full": "pilot"}


def stage_dir(model: str, stage: str) -> Path:
    base = DATA.resolve() / "phase7-local" / model / stage
    other_stages = [
        DATA / "phase7-local" / other_model / other_stage
        for other_model in MODELS for other_stage in TOTALS
        if (other_model, other_stage) != (model, stage)
    ]
    protected = (SOURCE, DATA / "vector-index.npz", *(
        directory / name for directory in (DATA / "submission-fbea08b", DATA / "phase6-development", *other_stages)
        for name in ("papers.sqlite3", "vector-index.npz")
    ))
    if base.resolve() != base:
        raise ValueError("Local stage directory must be independent of existing data")
    for name in ("papers.sqlite3", "vector-index.npz"):
        path = base / name
        if path.resolve() != path or (path.is_file() and any(
            item.is_file() and path.samefile(item) for item in protected
        )):
            raise ValueError("Local artifact aliases protected data")
    return base


def connect(path: Path, mode: str) -> sqlite3.Connection:
    return sqlite3.connect(path.resolve(strict=True).as_uri() + f"?mode={mode}", uri=True, timeout=30)


def prepare_seed(base: Path) -> None:
    destination = base / "papers.sqlite3"
    initialize_database(destination)
    with closing(connect(SOURCE, "ro")) as source, closing(connect(destination, "rw")) as target, target:
        target.execute("BEGIN IMMEDIATE")
        if not target.execute("SELECT 1 FROM papers LIMIT 1").fetchone():
            rows = source.execute("SELECT * FROM papers ORDER BY id").fetchall()
            if len(rows) != TOTALS["seed"]:
                raise ValueError("Expected the original 1,000 paper metadata rows")
            placeholders = ",".join("?" for _ in rows[0])
            target.executemany(f"INSERT INTO papers VALUES ({placeholders})", rows)


def verify(base: Path, model: LocalModel, stage: str) -> Index:
    with closing(connect(base / "papers.sqlite3", "ro")) as db, closing(connect(SOURCE, "ro")) as original:
        if db.execute("PRAGMA integrity_check").fetchone() != ("ok",) or db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("SQLite checks failed")
        metadata = db.execute("SELECT metadata FROM local_embedding_space WHERE id = 1").fetchone()
        if metadata != (model.metadata,):
            raise ValueError("SQLite embedding space does not match the selected model")
        index = Index.load(base / "vector-index.npz")
        if (index.model_id, index.dimension, index.embedding_space) != (model.model_id, model.dimension, model.metadata):
            raise ValueError("Snapshot does not match the selected model")
        rows = db.execute("SELECT * FROM papers ORDER BY id").fetchall()
        originals = original.execute("SELECT * FROM papers ORDER BY id").fetchall()
        if len(originals) != TOTALS["seed"] or len(rows) != TOTALS[stage] or rows[:len(originals)] != originals:
            raise ValueError("Unexpected corpus count or original metadata changed")
        catalog = {row[0]: (row[3], row[4]) for row in rows}
        index.validate_mapping(catalog)
        if list(index.paper_ids) != list(catalog):
            raise ValueError("Some papers lack index vectors")
        if stage in PREVIOUS and Counter((row[6], row[8][:7]) for row in rows[len(originals):]) != month_quotas(plan(stage)):
            raise ValueError("Actual publication strata differ from the sampling plan")
        for i, (paper_id, blob) in enumerate(db.execute("SELECT paper_id, vector FROM paper_embeddings ORDER BY paper_id")):
            if i >= len(index.paper_ids) or paper_id != index.paper_ids[i] or not np.array_equal(
                np.frombuffer(blob, dtype="<f4"), index.vectors[i],
            ):
                raise ValueError("Snapshot and SQLite checkpoint vectors differ")
        if db.execute("SELECT count(*) FROM paper_embeddings").fetchone() != (len(index.paper_ids),):
            raise ValueError("Checkpoint count differs from snapshot")
        distribution = {
            "year": dict(sorted(Counter(row[8][:4] for row in rows).items())),
            "month": dict(sorted(Counter(row[8][:7] for row in rows).items())),
            "category": dict(sorted(Counter(row[6] for row in rows).items())),
        }
    print(json.dumps({"vectors": len(index.paper_ids), "dimension": index.dimension,
                      "index_bytes": (base / "vector-index.npz").stat().st_size,
                      "corpus_version": index.corpus_version, **distribution}), flush=True)
    return index


def ingest(base: Path, model_key: str, stage: str) -> None:
    prior_stage = PREVIOUS[stage]
    previous = stage_dir(model_key, prior_stage)
    verify(previous, MODELS[model_key], prior_stage)
    target = base / "papers.sqlite3"
    base.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        with TemporaryDirectory(dir=base) as temporary:
            copy = Path(temporary) / "papers.sqlite3"
            with closing(connect(previous / "papers.sqlite3", "ro")) as source, closing(sqlite3.connect(copy)) as destination:
                source.backup(destination)
            try:
                os.link(copy, target)
            except FileExistsError:
                pass
    with closing(connect(target, "rw")) as db, httpx.Client(
        timeout=30, limits=httpx.Limits(max_connections=1),
        headers={"User-Agent": "ResearchGraph/0.7 (academic literature discovery)"},
    ) as client:
        feed = ArxivFeed(client, DATA / "phase7-local" / "arxiv-cache")
        strata = plan(stage)
        for number, item in enumerate(strata, 1):
            count = ingest_category(db, feed, item.category, item.quota, item.first, item.last, preserve_existing=True)
            print(f"{number}/{len(strata)} {item.category} {item.first:%Y-%m}: {count}/{item.quota}", flush=True)
            if count != item.quota:
                raise ValueError("Publication stratum quota was not met")


async def generate(base: Path, provider: LocalProvider, stage: str, batch_size: int) -> None:
    with closing(connect(base / "papers.sqlite3", "rw")) as db:
        if db.execute("SELECT count(*) FROM papers").fetchone() != (TOTALS[stage],):
            raise ValueError("Complete the metadata stage before generating embeddings")
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS local_embedding_space (
                       id INTEGER PRIMARY KEY CHECK (id = 1), metadata TEXT NOT NULL)""")
            saved = db.execute("SELECT metadata FROM local_embedding_space WHERE id = 1").fetchone()
            if saved is None:
                if db.execute("SELECT count(*) FROM paper_embeddings").fetchone() != (0,):
                    raise ValueError("Refusing existing embeddings without a local model identity")
                db.execute("INSERT INTO local_embedding_space VALUES (1, ?)", (provider.metadata,))
            elif saved != (provider.metadata,):
                raise ValueError("Checkpoint embedding space differs from the selected model")

        def progress(stats):
            rate = (stats.processed - stats.failed) / stats.elapsed if stats.elapsed else 0
            eta = f"{(stats.total - stats.indexed) / rate:.1f}s" if rate else "pending"
            if stats.processed == 0 or stats.processed % 64 == 0 or stats.indexed == stats.total:
                print(f"{stats.indexed}/{stats.total} vectors | {stats.failed} failed | "
                      f"{rate:.2f}/s | ETA {eta} | {stats.elapsed:.1f}s elapsed", flush=True)

        stats = await index_corpus(
            db, base / "vector-index.npz", provider, provider.dimension, concurrency=1, batch_size=batch_size,
            progress=progress, on_failure=lambda i, reason: print(f"Paper {i}: {reason}", flush=True),
            embedding_space=provider.metadata,
        )
        if stats.total != stats.indexed or stats.failed:
            raise ValueError("Index incomplete. Re-run the same stage to resume.")


def benchmark(provider: LocalProvider, batch_size: int) -> None:
    with closing(connect(SOURCE, "ro")) as db:
        rows = db.execute("""
            WITH sample AS (
              SELECT title, abstract, primary_category, row_number() OVER (
                PARTITION BY primary_category ORDER BY (id * 8191) % 1009, id) AS n FROM papers
            )
            SELECT title, abstract FROM sample WHERE n <= 16 ORDER BY n, primary_category
        """).fetchall()
    provider.encode(["How do robots learn from demonstrations?"], query=True)
    started = perf_counter()
    encoded = []
    for offset in range(0, len(rows), batch_size):
        encoded.append(provider.encode([paper_input(*row) for row in rows[offset:offset + batch_size]], query=False))
    elapsed = perf_counter() - started
    papers = np.concatenate(encoded)
    queries_path = BACKEND_DIR.parent / "evaluation" / "queries.jsonl"
    queries = [json.loads(line) for line in queries_path.read_text(encoding="utf-8").splitlines() if line]
    groups: dict[str, list[np.ndarray]] = {}
    durations = []
    for row in queries:
        start = perf_counter()
        vector = provider.encode([row["query"]], query=True)[0]
        durations.append((perf_counter() - start) * 1000)
        groups.setdefault(row["need"], []).append(np.argsort(-(papers @ vector), kind="stable")[:5])
    overlaps = [len(set(first) & set(second)) for group in groups.values()
                for i, first in enumerate(group) for second in group[i + 1:]]
    result = {"model": provider.model_id, "papers": len(rows), "seconds": round(elapsed, 3),
              "papers_per_second": round(len(rows) / elapsed, 2),
              "median_query_embedding_ms": round(median(durations), 2),
              "mean_sample_overlap_at_5": round(sum(overlaps) / len(overlaps), 3),
              "peak_process_mib": round(peak_process_bytes() / 2**20, 1)}
    print(json.dumps(result), flush=True)


def peak_process_bytes() -> int:
    if sys.platform != "win32":
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return usage if sys.platform == "darwin" else usage * 1024

    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("faults", wintypes.DWORD), ("peak", ctypes.c_size_t),
                    ("remaining", ctypes.c_size_t * 7)]

    process = ctypes.windll.kernel32.GetCurrentProcess
    process.restype = wintypes.HANDLE
    counters = Counters()
    counters.size = ctypes.sizeof(counters)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(
        wintypes.HANDLE(process()), ctypes.byref(counters), counters.size,
    ):
        raise OSError("Cannot read process peak working set")
    return counters.peak


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "benchmark", "ingest", "index", "verify"))
    parser.add_argument("--model", choices=MODELS, default="e5-small")
    parser.add_argument("--stage", choices=TOTALS, default="seed")
    parser.add_argument("--batch-size", type=int, choices=range(1, 33), default=8)
    args = parser.parse_args()
    settings = Settings()
    try:
        base = stage_dir(args.model, args.stage)
        model = MODELS[args.model]
        if args.action == "prepare":
            if args.stage != "seed":
                raise ValueError("Use ingest to prepare expansion stages")
            prepare_seed(base)
        elif args.action == "ingest":
            if args.stage == "seed":
                raise ValueError("Use prepare for the seed stage")
            ingest(base, args.model, args.stage)
        elif args.action == "verify":
            verify(base, model, args.stage)
        else:
            provider = LocalProvider(model, settings.local_model_root, settings.local_threads)
            if args.action == "benchmark":
                benchmark(provider, args.batch_size)
            else:
                asyncio.run(generate(base, provider, args.stage, args.batch_size))
                verify(base, model, args.stage)
    except (OSError, EmbeddingError, ValueError, RuntimeError, sqlite3.Error) as error:
        parser.exit(1, f"Local corpus stopped: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
