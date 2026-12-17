import hashlib
import json
import re
import sqlite3
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from xml.etree import ElementTree as ET

import httpx

from app.core.files import atomic_write

CATEGORIES = ("cs.AI", "cs.LG", "cs.CV", "cs.CL", "cs.RO", "cs.CR", "cs.DS", "cs.SE")
ENDPOINT = "https://export.arxiv.org/api/query"
PAGE_SIZE = 100
REQUEST_INTERVAL = 3.1
CACHE_TTL = 24 * 60 * 60
NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
IDENTIFIER = (
    r"https?://(?:export\.)?arxiv\.org/abs/"
    r"(\d{4}\.\d{4,5}|[a-zA-Z-]+(?:\.[a-zA-Z-]+)?/\d{7})(?:v[1-9]\d*)?"
)


class ArxivRateLimited(RuntimeError):
    pass


@dataclass(frozen=True)
class Paper:
    external_id: str
    title: str
    abstract: str
    authors: tuple[str, ...]
    primary_category: str
    additional_categories: tuple[str, ...]
    published_at: str
    updated_at: str | None
    original_url: str


def _text(node: ET.Element, find: str) -> str:
    return " ".join((node.findtext(find, default="", namespaces=NS) or "").split())


def _utc_timestamp(value: str) -> str:
    timestamp = datetime.fromisoformat(value)
    if timestamp.tzinfo is None:
        raise ValueError("Missing arXiv timestamp zone")
    return timestamp.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _parse_entry(entry: ET.Element) -> Paper | None:
    match = re.fullmatch(IDENTIFIER, _text(entry, "atom:id"))
    title, abstract = _text(entry, "atom:title"), _text(entry, "atom:summary")
    main_category = entry.find("arxiv:primary_category", NS)
    category = main_category.get("term", "").strip() if main_category is not None else ""
    authors = tuple(
        name
        for author in entry.findall("atom:author", NS)
        if (name := _text(author, "atom:name"))
    )
    if not all((match, title, abstract, category, authors)):
        return None
    try:
        published = _utc_timestamp(_text(entry, "atom:published"))
        updated_text = _text(entry, "atom:updated")
        updated = _utc_timestamp(updated_text) if updated_text else None
    except ValueError:
        return None
    if updated is not None and updated < published:
        return None
    categories = dict.fromkeys(
        node.get("term", "").strip() for node in entry.findall("atom:category", NS)
    )
    paper_id = match.group(1)
    return Paper(
        paper_id, title, abstract, authors, category,
        tuple(term for term in categories if term and term != category),
        published, updated, f"https://arxiv.org/abs/{paper_id}",
    )


def parse_feed(content: bytes) -> tuple[list[Paper], int]:
    if b"<!DOCTYPE" in content.upper():
        raise ValueError("Unexpected document type in arXiv response")
    try:
        root = ET.fromstring(content)
    except ET.ParseError:
        raise ValueError("Invalid arXiv Atom response") from None
    if root.tag != f"{{{NS['atom']}}}feed":
        raise ValueError("Expected an arXiv Atom feed")
    entries = root.findall("atom:entry", NS)
    if any(_text(entry, "atom:title") == "Error" for entry in entries):
        raise ValueError("arXiv returned an Atom error")
    papers = [paper for entry in entries if (paper := _parse_entry(entry)) is not None]
    return papers, len(entries)


def store_papers(
    connection: sqlite3.Connection, papers: list[Paper], *, preserve_existing: bool = False
) -> None:
    on_conflict = "DO NOTHING" if preserve_existing else """
            DO UPDATE SET
                title = excluded.title, abstract = excluded.abstract,
                authors_json = excluded.authors_json,
                primary_category = excluded.primary_category,
                additional_categories_json = excluded.additional_categories_json,
                published_at = excluded.published_at, updated_at = excluded.updated_at,
                original_url = excluded.original_url
            WHERE COALESCE(excluded.updated_at, excluded.published_at) >
                  COALESCE(papers.updated_at, papers.published_at)
    """
    with connection:
        connection.executemany(
            f"""
            INSERT INTO papers (
                source, external_id, title, abstract, authors_json, primary_category,
                additional_categories_json, published_at, updated_at, original_url
            ) VALUES ('arxiv', ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (source, external_id) {on_conflict}
            """,
            (
                (
                    paper.external_id, paper.title, paper.abstract,
                    json.dumps(paper.authors, ensure_ascii=False), paper.primary_category,
                    json.dumps(paper.additional_categories, ensure_ascii=False),
                    paper.published_at, paper.updated_at, paper.original_url,
                )
                for paper in papers
            ),
        )


class ArxivFeed:
    def __init__(self, client: httpx.Client, cache_dir: Path) -> None:
        self._client = client
        self._cache_dir = cache_dir
        self._next_request = 0.0

    def page(self, query: str, offset: int) -> tuple[list[Paper], int]:
        params = {
            "search_query": query,
            "start": offset,
            "max_results": PAGE_SIZE,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }
        cache_key = hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()
        path = self._cache_dir / f"{cache_key}.xml"
        if path.is_file() and time.time() - path.stat().st_mtime < CACHE_TTL:
            return parse_feed(path.read_bytes())

        for attempt in range(3):
            time.sleep(max(0, self._next_request - time.monotonic()))
            self._next_request = time.monotonic() + REQUEST_INTERVAL
            try:
                response = self._client.get(ENDPOINT, params=params)
            except httpx.TransportError:
                error = RuntimeError("arXiv metadata transport request failed")
            else:
                if response.is_success:
                    parsed = parse_feed(response.content)
                    atomic_write(path, lambda file: file.write(response.content))
                    return parsed
                status = response.status_code
                error = RuntimeError(f"arXiv metadata request returned HTTP {status}")
                if status == 429:
                    raise ArxivRateLimited("arXiv returned HTTP 429. Resume ingestion later.")
                if status < 500:
                    raise error
            if attempt == 2:
                raise error
            self._next_request = max(self._next_request, time.monotonic() + 4 * 2**attempt)
        raise AssertionError("Unreachable arXiv retry state")


def ingest_category(
    connection: sqlite3.Connection,
    feed: ArxivFeed,
    category: str,
    target: int,
    first: date,
    last: date,
    *,
    refresh: bool = False,
    preserve_existing: bool = False,
) -> int:
    if refresh and preserve_existing:
        raise ValueError("Refresh cannot replace metadata in an additive run")
    query = f"cat:{category} AND submittedDate:[{first:%Y%m%d}0000 TO {last:%Y%m%d}2359]"
    if not refresh:
        existing = connection.execute(
            """
            SELECT external_id FROM papers
            WHERE source = 'arxiv' AND primary_category = ?
              AND substr(published_at, 1, 10) BETWEEN ? AND ?
            """,
            (category, first.isoformat(), last.isoformat()),
        )
        known_ids = {row[0] for row in existing}
    else:
        known_ids = set()
    existing_ids = (
        {row[0] for row in connection.execute("SELECT external_id FROM papers WHERE source = 'arxiv'")}
        if preserve_existing else set()
    )

    for offset in range(0, 30000, PAGE_SIZE):
        if len(known_ids) >= target:
            break
        papers, raw_count = feed.page(query, offset)
        selected = []
        for paper in papers:
            if (
                paper.primary_category == category
                and paper.external_id not in known_ids
                and paper.external_id not in existing_ids
                and first.isoformat() <= paper.published_at[:10] <= last.isoformat()
            ):
                selected.append(paper)
                known_ids.add(paper.external_id)
                if len(known_ids) >= target:
                    break
        store_papers(connection, selected, preserve_existing=preserve_existing)
        if raw_count < PAGE_SIZE:
            break
    return len(known_ids)
