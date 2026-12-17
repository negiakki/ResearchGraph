import sqlite3
from contextlib import closing
from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("schema.sql")
FTS_PATH = Path(__file__).with_name("fts.sql")


def initialize_database(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    with closing(sqlite3.connect(path)) as connection:
        # Explicit transaction keeps a failed schema change from applying partially.
        connection.executescript(f"BEGIN;\n{schema}\nCOMMIT;")
        # Lock before checking whether this database needs its first FTS build.
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            exists = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'papers_fts'"
            ).fetchone()
            if exists is None:
                statement = ""
                for line in FTS_PATH.read_text(encoding="utf-8").splitlines(keepends=True):
                    statement += line
                    if sqlite3.complete_statement(statement):
                        connection.execute(statement)
                        statement = ""
                if statement.strip():
                    raise ValueError("Incomplete FTS setup statement")
