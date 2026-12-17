import sqlite3
from contextlib import closing

import httpx
import pytest

from app.core.config import BACKEND_DIR, Settings
from app.main import create_app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_startup_initializes_database_and_exposes_health(tmp_path):
    database_path = tmp_path / "data" / "papers.sqlite3"
    app = create_app(Settings(_env_file=None, database_path=database_path))

    # A second startup must be safe against the existing database.
    for _ in range(2):
        async with app.router.lifespan_context(app), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/health")
            assert response.status_code == 200
            assert response.json() == {"status": "ok", "service": "ResearchGraph"}

    with closing(sqlite3.connect(database_path)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM papers").fetchone() == (0,)
        insert = """
            INSERT INTO papers (
                source, external_id, title, abstract, authors_json,
                primary_category, published_at, original_url
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        row = (
            "test", "test-id", "Fixture title", "Fixture abstract",
            "[]", "cs.AI", "2026-01-01", "https://example.invalid/paper",
        )
        connection.execute(insert, row)
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE constraint"):
            connection.execute(insert, row)


@pytest.mark.parametrize("origin", ["http://localhost:3000", "http://127.0.0.1:3000"])
@pytest.mark.anyio
async def test_local_frontend_cors(tmp_path, origin):
    app = create_app(Settings(_env_file=None, database_path=tmp_path / "papers.sqlite3"))

    async with app.router.lifespan_context(app), httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/health", headers={"Origin": origin})
        assert response.headers["access-control-allow-origin"] == origin

        denied = await client.get("/health", headers={"Origin": "https://example.invalid"})
        assert "access-control-allow-origin" not in denied.headers


def test_env_file_uses_local_defaults_for_blank_paths(tmp_path, monkeypatch):
    for name in ("DATABASE_PATH", "VECTOR_INDEX_PATH", "BHARATGEN_MODEL"):
        monkeypatch.delenv(name, raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text(
        "DATABASE_PATH=\nVECTOR_INDEX_PATH=\nBHARATGEN_MODEL=param2-embedding\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.database_path == BACKEND_DIR / "data" / "papers.sqlite3"
    assert settings.vector_index_path == BACKEND_DIR / "data" / "vector-index.npz"
    assert settings.bharatgen_model == "param2-embedding"
