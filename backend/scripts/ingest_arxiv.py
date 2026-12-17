import argparse
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

import httpx

from app.core.config import BACKEND_DIR, Settings
from app.db.database import initialize_database
from app.services.ingestion.arxiv import CATEGORIES, ArxivFeed, ArxivRateLimited, ingest_category


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest official arXiv metadata into SQLite")
    parser.add_argument("--categories", nargs="+", choices=CATEGORIES, default=CATEGORIES)
    parser.add_argument("--per-category", type=int, default=6, help="Target within this date range")
    parser.add_argument("--from-date", type=date.fromisoformat, default=date(2024, 1, 1))
    parser.add_argument("--to-date", type=date.fromisoformat, default=date(2024, 12, 31))
    parser.add_argument("--database", type=Path, default=Settings().database_path)
    parser.add_argument("--cache-dir", type=Path, default=BACKEND_DIR / "data" / "arxiv-cache")
    parser.add_argument("--refresh", action="store_true", help="Reprocess existing IDs from the feed")
    args = parser.parse_args()
    if args.per_category <= 0 or args.from_date > args.to_date:
        parser.error("Choose a positive target and a valid date range")

    initialize_database(args.database)
    failures = False
    with closing(sqlite3.connect(args.database)) as db, httpx.Client(
        timeout=30,
        limits=httpx.Limits(max_connections=1),
        headers={"User-Agent": "ResearchGraph/0.2 (academic arXiv metadata ingestion)"},
    ) as client:
        feed = ArxivFeed(client, args.cache_dir)
        for category in dict.fromkeys(args.categories):
            try:
                count = ingest_category(
                    db, feed, category, args.per_category, args.from_date, args.to_date,
                    refresh=args.refresh,
                )
                failures |= count < args.per_category
                print(f"{category}: {count}/{args.per_category} unique papers in range", flush=True)
            except ArxivRateLimited as error:
                failures = True
                print(f"{category}: {error}", flush=True)
                break
            except (RuntimeError, ValueError) as error:
                failures = True
                print(f"{category}: {error}", flush=True)

        total = db.execute("SELECT COUNT(*) FROM papers WHERE source = 'arxiv'").fetchone()[0]
        print(f"SQLite corpus: {total} unique arXiv papers")
    return int(failures)


if __name__ == "__main__":
    raise SystemExit(main())
