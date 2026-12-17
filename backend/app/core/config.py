from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    bharatgen_api_key: SecretStr = SecretStr("")
    bharatgen_base_url: str = "https://api-3cf4b59f.bharatgen.com/v1"
    bharatgen_model: str = "param2-embedding"
    bharatgen_timeout_seconds: float = Field(default=30, gt=0, le=120)
    bharatgen_concurrency: int = Field(default=2, ge=1, le=8)
    bharatgen_batch_size: int = Field(default=2, ge=1, le=2)
    database_path: Path = BACKEND_DIR / "data" / "papers.sqlite3"
    vector_index_path: Path = BACKEND_DIR / "data" / "vector-index.npz"
    query_cache_enabled: bool = False
    query_cache_path: Path = BACKEND_DIR / "data" / "query-cache.sqlite3"
    cors_origins: tuple[str, ...] = (
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    )

    @field_validator("database_path", "vector_index_path", "query_cache_path")
    @classmethod
    def resolve_storage_path(cls, value: Path) -> Path:
        return (BACKEND_DIR / value.expanduser()).resolve()
