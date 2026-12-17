import asyncio

import httpx
import pytest

from app.core.config import Settings
from app.services.embeddings import bharatgen


def payload(*values):
    return {
        "model": bharatgen.MODEL_ID,
        "data": [
            {"index": index, "embedding": [value] * bharatgen.DIMENSION}
            for index, value in reversed(list(enumerate(values)))
        ],
        "usage": {"total_tokens": 2},
    }


def test_parse_orders_vectors_by_response_index():
    assert [vector[0] for vector in bharatgen.parse_embeddings(payload(1.0, 2.0), 2)] == [1, 2]


@pytest.mark.parametrize("modify", [
    lambda result: result.update(model="other-model"),
    lambda result: result.update(data=[]),
    lambda result: result["data"][0].update(index=0),
    lambda result: result["data"][0].update(index=True),
    lambda result: result["data"][0].update(embedding=[0.2]),
    lambda result: result["data"][0]["embedding"].__setitem__(2, float("nan")),
    lambda result: result["data"][0]["embedding"].__setitem__(2, float("inf")),
    lambda result: result["data"][0]["embedding"].__setitem__(2, "0.5"),
])
def test_invalid_responses_are_rejected(modify):
    result = payload(1.0, 2.0)
    modify(result)
    with pytest.raises(bharatgen.EmbeddingError):
        bharatgen.parse_embeddings(result, 2)


def test_retries_network_and_transient_statuses_then_returns_ordered_batch(monkeypatch):
    responses = iter([None, 429, 503, 200])
    pauses = []

    async def pause(delay):
        pauses.append(delay)

    def handler(request):
        assert request.url == f"{bharatgen.OFFICIAL_BASE_URL}/embeddings"
        assert request.headers["Authorization"] == "Bearer unit-test-token"
        assert b'"input":["first","second"]' in request.content
        status = next(responses)
        if status is None:
            raise httpx.ConnectError("Synthetic outage")
        if status != 200:
            return httpx.Response(status, headers={"Retry-After": "0"})
        return httpx.Response(200, json=payload(1., 2.))

    async def run():
        settings = Settings(_env_file=None, bharatgen_api_key="unit-test-token")
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            provider = bharatgen.BharatGenProvider(settings, client)
            return await provider.embed_batch(["first", "second"])

    monkeypatch.setattr(bharatgen.asyncio, "sleep", pause)
    assert [row[0] for row in asyncio.run(run())] == [1, 2]
    assert pauses == [1, 2, 4]


@pytest.mark.parametrize(("status", "retry_after"), [(401, "0"), (422, "0"), (429, "120")])
def test_no_redundant_requests_on_permanent_error_or_long_retry_after(status, retry_after):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(status, headers={"Retry-After": retry_after})

    async def run():
        settings = Settings(_env_file=None, bharatgen_api_key="unit-test-token")
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            provider = bharatgen.BharatGenProvider(settings, client)
            with pytest.raises(bharatgen.EmbeddingError) as caught:
                await provider.embed("first")
            assert caught.value.status_code == status

    asyncio.run(run())
    assert len(calls) == 1
