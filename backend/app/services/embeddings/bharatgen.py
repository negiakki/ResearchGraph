import asyncio
import logging
import math
from collections.abc import Sequence
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import httpx

from app.core.config import Settings
from app.services.embeddings.provider import Embedding

MODEL_ID = "param2-embedding"
DIMENSION = 2048
OFFICIAL_BASE_URL = "https://api-3cf4b59f.bharatgen.com/v1"
MAX_ATTEMPTS = 4
MAX_RETRY_DELAY = 60
logger = logging.getLogger(__name__)


class EmbeddingError(RuntimeError):
    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def parse_embeddings(payload: object, count: int) -> list[Embedding]:
    if not isinstance(payload, dict) or payload.get("model") != MODEL_ID:
        raise EmbeddingError("Unexpected BharatGen response model or object")
    data = payload.get("data")
    if not isinstance(data, list) or len(data) != count:
        raise EmbeddingError("BharatGen returned an unexpected number of vectors")

    by_index: dict[int, Embedding] = {}
    for item in data:
        if not isinstance(item, dict):
            raise EmbeddingError("Invalid BharatGen data entry")
        index = item.get("index")
        if type(index) is not int or not 0 <= index < count or index in by_index:
            raise EmbeddingError("Invalid or duplicate BharatGen response index")
        vector = item.get("embedding")
        if not isinstance(vector, list) or len(vector) != DIMENSION:
            raise EmbeddingError(f"Expected {DIMENSION}-dimensional BharatGen vector")
        try:
            valid = all(type(value) in (int, float) and math.isfinite(value) for value in vector)
        except OverflowError:
            valid = False
        if not valid:
            raise EmbeddingError("BharatGen vector contains invalid values")
        by_index[index] = vector

    return [by_index[index] for index in range(count)]


def retry_after_seconds(value: str | None) -> float | None:
    if value is None:
        return None
    if value.strip().isascii() and value.strip().isdecimal():
        return float(value)
    try:
        retry_at = parsedate_to_datetime(value)
        if retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=UTC)
        return max(0, (retry_at - datetime.now(UTC)).total_seconds())
    except (ValueError, TypeError, OverflowError):
        return None


class BharatGenProvider:
    def __init__(self, settings: Settings, client: httpx.AsyncClient) -> None:
        base_url = settings.bharatgen_base_url.rstrip("/")
        if base_url != OFFICIAL_BASE_URL or settings.bharatgen_model != MODEL_ID:
            raise EmbeddingError("Expected the verified BharatGen URL and Param 2 embedding model")
        key = settings.bharatgen_api_key.get_secret_value().strip()
        if not key:
            raise EmbeddingError("Configure BHARATGEN_API_KEY in backend/.env")
        self._url = f"{base_url}/embeddings"
        self._headers = {"Authorization": f"Bearer {key}"}
        self._client = client
        self._timeout = settings.bharatgen_timeout_seconds
        self._slots = asyncio.Semaphore(settings.bharatgen_concurrency)
        self._batch_size = settings.bharatgen_batch_size
        self._retry_until = 0.0

    @property
    def model_id(self) -> str:
        return MODEL_ID

    async def embed(self, text: str) -> Embedding:
        return (await self._request(text, 1))[0]

    async def embed_batch(self, texts: Sequence[str]) -> list[Embedding]:
        chunks = [list(texts[i : i + self._batch_size]) for i in range(0, len(texts), self._batch_size)]
        responses = await asyncio.gather(
            *(self._request(chunk[0] if len(chunk) == 1 else chunk, len(chunk)) for chunk in chunks),
            return_exceptions=True,
        )
        vectors: list[Embedding] = []
        for response in responses:
            if isinstance(response, BaseException):
                raise response
            vectors.extend(response)
        return vectors

    async def _request(self, text: str | list[str], count: int) -> list[Embedding]:
        if any(not value.strip() for value in ([text] if isinstance(text, str) else text)):
            raise EmbeddingError("Embedding input is empty")
        loop = asyncio.get_running_loop()
        for attempt in range(MAX_ATTEMPTS):
            server_delay = None
            async with self._slots:
                while (wait := self._retry_until - loop.time()) > 0:
                    if wait > MAX_RETRY_DELAY:
                        raise EmbeddingError(
                            "BharatGen Retry-After exceeds the retry window", status_code=429
                        )
                    await asyncio.sleep(wait)
                try:
                    response = await self._client.post(
                        self._url,
                        json={"model": self.model_id, "input": text},
                        headers=self._headers,
                        timeout=self._timeout,
                        follow_redirects=False,
                    )
                except httpx.TransportError:
                    error = EmbeddingError("BharatGen transport request failed")
                else:
                    status = response.status_code
                    if response.is_success:
                        try:
                            payload = response.json()
                        except ValueError:
                            raise EmbeddingError("BharatGen returned invalid JSON") from None
                        return parse_embeddings(payload, count)
                    error = EmbeddingError(f"BharatGen returned HTTP {status}", status_code=status)
                    if status != 429 and not 500 <= status < 600:
                        raise error
                    server_delay = retry_after_seconds(response.headers.get("Retry-After"))
                    if status == 429:
                        cooldown = server_delay if server_delay is not None else 2**attempt
                        self._retry_until = max(self._retry_until, loop.time() + cooldown)
            delay = max(2**attempt, server_delay or 0)
            if attempt == MAX_ATTEMPTS - 1 or delay > MAX_RETRY_DELAY:
                raise error
            logger.warning("Retrying BharatGen after %s in %.1fs", error, delay)
            await asyncio.sleep(delay)
        raise AssertionError("Unreachable retry state")
