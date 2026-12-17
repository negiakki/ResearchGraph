import json
import sqlite3
from collections import Counter
from collections.abc import Collection
from contextlib import closing
from pathlib import Path
from unicodedata import category

from app.models.exploration import BrowseParams, CategoryCount, Filters, Paper, PaperPage, PublicationYearCount, Sort


def _where(filters: Filters) -> tuple[str, list[str]]:
    clauses = []
    params = []
    if filters.categories:
        placeholders = ", ".join("?" for _ in filters.categories)
        clauses.append(f"p.primary_category IN ({placeholders})")
        params.extend(filters.categories)
    if filters.year_from is not None:
        clauses.append("p.published_at >= ?")
        params.append(f"{filters.year_from:04d}-01-01")
    if filters.year_to is not None:
        clauses.append("p.published_at < ?")
        params.append(f"{filters.year_to + 1:04d}-01-01")
    return (" AND " + " AND ".join(clauses) if clauses else ""), params


def _paper(row: sqlite3.Row) -> Paper:
    fields = dict(row)
    fields["authors"] = json.loads(fields.pop("authors_json"))
    fields["additional_categories"] = json.loads(fields.pop("additional_categories_json"))
    return Paper.model_validate(fields)


def keyword_expression(query: str) -> str:
    terms = "".join(
        char if (kind := category(char))[0] in "LNM" or kind == "Co" else " " for char in query
    ).split()
    return " OR ".join(f'"{term}"' for term in dict.fromkeys(terms))


class PaperRepository:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path

    def _connection(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=15)
        connection.row_factory = sqlite3.Row
        return connection

    def text_catalog(self) -> dict[int, tuple[str, str]]:
        with closing(self._connection()) as db:
            return {row["id"]: (row["title"], row["abstract"]) for row in db.execute(
                "SELECT id, title, abstract FROM papers"
            )}

    def get(self, paper_id: int) -> Paper | None:
        with closing(self._connection()) as db:
            row = db.execute("SELECT * FROM papers WHERE id = ?", (paper_id,)).fetchone()
        return _paper(row) if row is not None else None

    def page(self, params: BrowseParams) -> PaperPage:
        where, values = _where(params)
        with closing(self._connection()) as db:
            db.execute("BEGIN")
            total = db.execute(f"SELECT count(*) FROM papers p WHERE 1 {where}", values).fetchone()[0]
            rows = db.execute(
                f"""SELECT p.* FROM papers p WHERE 1 {where}
                ORDER BY p.published_at DESC, p.id LIMIT ? OFFSET ?""",
                (*values, params.limit, params.offset),
            ).fetchall()
        return PaperPage(papers=[_paper(row) for row in rows], total=total, limit=params.limit, offset=params.offset)

    def summary(self) -> tuple[list[CategoryCount], int | None, int | None]:
        with closing(self._connection()) as db:
            db.execute("BEGIN")
            counts = [
                CategoryCount(category=name, paper_count=count)
                for name, count in db.execute(
                    "SELECT primary_category, count(*) FROM papers GROUP BY primary_category ORDER BY 1"
                )
            ]
            first, last = db.execute("SELECT min(published_at), max(published_at) FROM papers").fetchone()
        return counts, int(first[:4]) if first else None, int(last[:4]) if last else None

    def candidates(self, filters: Filters) -> list[tuple[int, str]]:
        where, params = _where(filters)
        with closing(self._connection()) as db:
            return [(row[0], row[1]) for row in db.execute(
                f"SELECT p.id, p.published_at FROM papers p WHERE 1 {where}", params
            )]

    def indexed_distribution(
        self, indexed_ids: Collection[int],
    ) -> tuple[list[CategoryCount], list[PublicationYearCount]]:
        categories: Counter[str] = Counter()
        years: Counter[int] = Counter()
        with closing(self._connection()) as db:
            for paper_id, primary, year in db.execute(
                "SELECT id, primary_category, substr(published_at, 1, 4) FROM papers"
            ):
                if paper_id in indexed_ids:
                    categories[primary] += 1
                    years[int(year)] += 1
        return (
            [CategoryCount(category=primary, paper_count=count) for primary, count in sorted(categories.items())],
            [PublicationYearCount(year=year, paper_count=count) for year, count in sorted(years.items())],
        )

    def by_ids(self, ids: list[int]) -> dict[int, Paper]:
        if not ids:
            return {}
        placeholders = ", ".join("?" for _ in ids)
        with closing(self._connection()) as db:
            return {
                row["id"]: _paper(row)
                for row in db.execute(f"SELECT * FROM papers WHERE id IN ({placeholders})", ids)
            }

    def keywords(self, query: str, filters: Filters, sort: Sort, limit: int) -> list[tuple[Paper, float]]:
        expression = keyword_expression(query)
        if not expression:
            return []
        where, params = _where(filters)
        order = "p.published_at DESC, keyword_rank, p.id" if sort == "publication_date" else "keyword_rank, p.id"
        with closing(self._connection()) as db:
            return [
                (_paper(row), -row["keyword_rank"])
                for row in db.execute(
                    f"""SELECT p.*, papers_fts.rank AS keyword_rank
                    FROM papers_fts JOIN papers p ON p.id = papers_fts.rowid
                    WHERE papers_fts MATCH ? AND rank MATCH 'bm25(2.0, 1.0)' {where}
                    ORDER BY {order}
                    LIMIT ?""",
                    (expression, *params, limit),
                )
            ]
