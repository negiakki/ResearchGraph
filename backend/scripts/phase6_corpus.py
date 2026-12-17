"""Plan, ingest, or validate the isolated Phase 6 corpus."""

import argparse
import json
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path
from zipfile import BadZipFile

import httpx
import numpy as np

from app.core.config import BACKEND_DIR
from app.core.files import atomic_write
from app.services.embeddings.bharatgen import DIMENSION, MODEL_ID
from app.services.embeddings.index import Index
from app.services.ingestion.arxiv import ArxivFeed, ingest_category
from app.services.ingestion.phase6 import STAGE_TOTALS, month_quotas, plan, year_totals

DATA = BACKEND_DIR / "data"
SUBMISSION = DATA / "submission-fbea08b"
DEVELOPMENT = DATA / "phase6-development"
PILOT_VALIDATED = DEVELOPMENT / "pilot-validated.json"
BASE_COMMIT = "fbea08b43087cc417c751ebb64dd9ff3bdb49ae5"


def read_only(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)


def development_database() -> Path:
    path = (DEVELOPMENT / "papers.sqlite3").resolve(strict=True)
    protected = (DATA / "papers.sqlite3", SUBMISSION / "papers.sqlite3")
    if path.parent != DEVELOPMENT or any(other.is_file() and path.samefile(other) for other in protected):
        raise ValueError("Development database aliases submitted data")
    return path


def verify_clone(db: sqlite3.Connection) -> set[int]:
    manifest = json.loads((DEVELOPMENT / "manifest.json").read_text(encoding="utf-8"))
    if (manifest.get("role"), manifest.get("source_commit")) != ("development", BASE_COMMIT):
        raise ValueError("Expected an isolated clone of the submitted catalog")

    with closing(read_only(SUBMISSION / "papers.sqlite3")) as baseline:
        original_ids = {row[0] for row in baseline.execute("SELECT id FROM papers")}
        if len(original_ids) != 1000:
            raise ValueError("The submitted backup does not contain 1,000 papers")
        for table, key in (("papers", "id"), ("paper_embeddings", "paper_id")):
            for original in baseline.execute(f"SELECT * FROM {table}"):
                current = db.execute(f"SELECT * FROM {table} WHERE {key} = ?", (original[0],)).fetchone()
                if current != original:
                    raise ValueError(f"Submitted {table} row {original[0]} diverged")
    return original_ids


def validate_stage(stage: str) -> None:
    with closing(read_only(development_database())) as db:
        original_ids = verify_clone(db)
        if db.execute("PRAGMA integrity_check").fetchone() != ("ok",) or db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("SQLite integrity check failed")
        rows = db.execute(
            "SELECT id,title,abstract,primary_category,published_at FROM papers ORDER BY id"
        ).fetchall()
        observed = Counter((category, published[:7]) for paper_id, _, _, category, published in rows
                           if paper_id not in original_ids)
        if dict(observed) != month_quotas(plan(stage)):
            raise ValueError("Actual additions differ from the planned category/month quotas")

        index = Index.load(DEVELOPMENT / "vector-index.npz")
        if (index.model_id, index.dimension) != (MODEL_ID, DIMENSION) or len(index.paper_ids) != STAGE_TOTALS[stage]:
            raise ValueError("Model, dimension, or vector count does not match this stage")
        manifest = db.execute("SELECT model_id, dimension FROM embedding_index_config WHERE id = 1").fetchone()
        if manifest != (MODEL_ID, DIMENSION):
            raise ValueError("SQLite embedding manifest is incompatible")
        index.validate_mapping({i: (title, abstract) for i, title, abstract, _, _ in rows})
        for expected_id, vector, (paper_id, blob) in zip(
            index.paper_ids, index.vectors,
            db.execute("SELECT paper_id, vector FROM paper_embeddings ORDER BY paper_id"), strict=True,
        ):
            if expected_id != paper_id or not np.array_equal(vector, np.frombuffer(blob, dtype="<f4")):
                raise ValueError(f"Embedding checkpoint and exported vector differ for paper {paper_id}")

    if stage == "pilot":
        atomic_write(PILOT_VALIDATED, lambda file: file.write(
            json.dumps({"source_commit": BASE_COMMIT, "validated_papers": 2000}).encode()
        ))
    print(f"Verified {len(rows)} papers, {len(index.paper_ids)} vectors and {len(original_ids)} unchanged submitted rows.")
    print(f"Index bytes: {(DEVELOPMENT / 'vector-index.npz').stat().st_size:,}")


def ingest_stage(stage: str) -> None:
    if stage == "full":
        if not PILOT_VALIDATED.is_file() or json.loads(PILOT_VALIDATED.read_text(encoding="utf-8")) != {
            "source_commit": BASE_COMMIT, "validated_papers": 2000,
        }:
            raise ValueError("Validate the 2,000-paper pilot before expanding the full corpus")

    with closing(sqlite3.connect(development_database().as_uri() + "?mode=rw", uri=True)) as db:
        verify_clone(db)
        strata = plan(stage)
        with httpx.Client(
            timeout=30, limits=httpx.Limits(max_connections=1),
            headers={"User-Agent": "ResearchGraph/0.2 (academic stratified arXiv metadata ingestion)"},
        ) as client:
            feed = ArxivFeed(client, DEVELOPMENT / "arxiv-cache")
            for number, item in enumerate(strata, 1):
                count = ingest_category(
                    db, feed, item.category, item.quota, item.first, item.last, preserve_existing=True,
                )
                print(f"{number}/{len(strata)} {item.category} {item.first:%Y-%m}: {count}/{item.quota}", flush=True)
                if count != item.quota:
                    raise ValueError("Stratum is short or overfilled. Review it without reallocating silently.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=STAGE_TOTALS, default="pilot")
    commands = parser.add_mutually_exclusive_group()
    commands.add_argument("--ingest", action="store_true", help="Fetch arXiv metadata into the development clone")
    commands.add_argument("--verify", action="store_true", help="Verify a completed development index against its quota")
    args = parser.parse_args()
    try:
        if args.ingest:
            ingest_stage(args.stage)
        elif args.verify:
            validate_stage(args.stage)
        else:
            strata = plan(args.stage)
            print(f"{args.stage}: add {sum(item.quota for item in strata):,} papers across {len(strata)} category/month windows")
            for year, count in year_totals(strata).items():
                windows = {item.first.month for item in strata if item.first.year == year}
                print(f"{year}: {count} additions across {len(windows)} publication months")
    except (OSError, ValueError, RuntimeError, sqlite3.Error, BadZipFile, KeyError, EOFError) as error:
        parser.exit(1, f"Phase 6 stopped: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
