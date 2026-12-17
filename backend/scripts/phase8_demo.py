"""Serve the largest fully validated E5-small corpus on local loopback."""

import argparse
import sqlite3
from pathlib import Path
from zipfile import BadZipFile

import uvicorn

from app.core.config import Settings
from app.main import create_app
from app.services.embeddings.local import MODELS
from scripts.phase7_local import TOTALS, stage_dir, verify

MODEL = "e5-small"


def select_stage(requested: str = "auto") -> tuple[str, Path]:
    candidates = ("full", "pilot", "seed") if requested == "auto" else (requested,)
    for stage in candidates:
        try:
            base = stage_dir(MODEL, stage)
            verify(base, MODELS[MODEL], stage)
        except (OSError, ValueError, TypeError, KeyError, EOFError, BadZipFile, sqlite3.Error) as error:
            print(f"{stage}: {error}", flush=True)
        else:
            return stage, base
    raise RuntimeError("No requested E5-small corpus passed validation")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("auto", *TOTALS), default="auto")
    parser.add_argument("--port", type=int, default=8007)
    parser.add_argument("--frontend-port", type=int, default=3007)
    args = parser.parse_args()
    try:
        stage, base = select_stage(args.stage)
    except RuntimeError as error:
        parser.exit(1, f"{error}\n")
    print(f"Starting {stage}: {TOTALS[stage]:,} searchable papers", flush=True)
    settings = Settings(
        embedding_backend="local", local_model=MODEL, local_data_dir=base,
        cors_origins=(f"http://127.0.0.1:{args.frontend_port}",), _env_file=None,
    )
    uvicorn.run(create_app(settings), host="127.0.0.1", port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
