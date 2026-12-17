import sqlite3
from contextlib import closing

import httpx
import pytest

from app.db.database import initialize_database
from app.services.ingestion.arxiv import ArxivFeed, parse_feed, store_papers


def atom(version=1, title="A bilingual  résumé", abstract="Computer   science"):
    return f"""<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
      <entry>
        <id>http://arxiv.org/abs/2401.12345v{version}</id>
        <title>{title}</title><summary>{abstract}</summary>
        <published>2024-01-01T15:00:00+05:30</published>
        <updated>2024-01-0{version}T10:00:00Z</updated>
        <author><name>  María López  </name></author>
        <arxiv:primary_category term="cs.CL"/>
        <category term="cs.CL"/><category term="cs.AI"/>
      </entry>
    </feed>""".encode()


def test_parse_normalizes_whitespace_and_version_and_preserves_unicode():
    papers, raw_count = parse_feed(atom())
    assert raw_count == 1
    paper = papers[0]
    assert paper.external_id == "2401.12345"
    assert paper.title == "A bilingual résumé"
    assert paper.abstract == "Computer science"
    assert paper.authors == ("María López",)
    assert paper.primary_category == "cs.CL"
    assert paper.additional_categories == ("cs.AI",)
    assert paper.published_at == "2024-01-01T09:30:00Z"
    assert paper.original_url == "https://arxiv.org/abs/2401.12345"


def test_rejects_empty_abstracts_and_non_atom_responses():
    assert parse_feed(atom(abstract="  ")) == ([], 1)
    with pytest.raises(ValueError, match="Invalid arXiv Atom"):
        parse_feed(b"<html>")


def test_upsert_deduplicates_versions_and_preserves_latest_metadata(tmp_path):
    path = tmp_path / "test.db"
    initialize_database(path)
    with closing(sqlite3.connect(path)) as db:
        store_papers(db, parse_feed(atom())[0])
        original_id = db.execute("SELECT id FROM papers").fetchone()[0]
        store_papers(db, parse_feed(atom(version=2, title="Updated title"))[0])
        store_papers(db, parse_feed(atom())[0])
        assert db.execute("SELECT id, title FROM papers").fetchall() == [(original_id, "Updated title")]


def test_valid_metadata_response_is_cached(tmp_path):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, content=atom())

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        feed = ArxivFeed(client, tmp_path)
        assert feed.page("cat:cs.CL", 0) == feed.page("cat:cs.CL", 0)
    assert len(calls) == 1
    assert len(list(tmp_path.glob("*.xml"))) == 1
