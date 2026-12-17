import sqlite3
from contextlib import closing
from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def initialize_database(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    with closing(sqlite3.connect(path)) as connection:
        # Explicit transaction keeps a failed schema change from applying partially.
        connection.executescript(f"BEGIN;\n{schema}\nCOMMIT;")
