import asyncio
import re
import time

import httpx

from app.core.config import Settings
from app.services.embeddings.bharatgen import DIMENSION, BharatGenProvider, EmbeddingError
from app.services.embeddings.index import normalized_vector

TEXTS = (
    "Machine learning for autonomous robots.",
    "स्वायत्त रोबोट के लिए मशीन लर्निंग।",
    "The history of medieval European architecture.",
)


async def start_timer(request: httpx.Request) -> None:
    request.extensions["probe_started"] = time.perf_counter()


async def observe(response: httpx.Response) -> None:
    await response.aread()
    elapsed = time.perf_counter() - response.request.extensions["probe_started"]
    limits = {
        name: value
        for name, value in response.headers.items()
        if (name == "retry-after" or "ratelimit" in name)
        and re.fullmatch(r"[\d., :\-]+", value, flags=re.ASCII)
    }
    print(f"HTTP {response.status_code} in {elapsed:.3f}s. Numeric rate-limit headers: {limits or 'none'}")
    if response.is_success:
        try:
            payload = response.json()
        except ValueError:
            return
        if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
            return
        entries = payload["data"]
        usage = payload.get("usage")
        print(f"  data entries: {len(entries)}. Usage object present: {isinstance(usage, dict)}")
        for item in entries:
            if isinstance(item, dict) and isinstance(item.get("embedding"), list):
                vector = item["embedding"]
                kinds = sorted({type(value).__name__ for value in vector})
                print(f"  dimensions: {len(vector)}. JSON value types: {', '.join(kinds)}")


async def probe() -> None:
    async with httpx.AsyncClient(event_hooks={"request": [start_timer], "response": [observe]}) as client:
        provider = BharatGenProvider(Settings(bharatgen_batch_size=2), client)
        sample = await provider.embed("Namaste from Param Embedding")
        normalized_vector(sample, DIMENSION)
        print("Single-vector schema, finite values and norm validated.")
        vectors = [normalized_vector(await provider.embed(text), DIMENSION) for text in TEXTS]
        first, translated, unrelated = vectors
        print(f"English–Hindi cosine: {float(first @ translated):.9f}")
        print(f"English–unrelated cosine: {float(first @ unrelated):.9f}")
        batch = await provider.embed_batch(TEXTS[:2])
        batch_cosines = [
            float(single @ normalized_vector(vector, DIMENSION))
            for single, vector in zip(vectors[:2], batch, strict=True)
        ]
        print("Batch-to-single cosine in input order:", ", ".join(f"{score:.6f}" for score in batch_cosines))


if __name__ == "__main__":
    try:
        asyncio.run(probe())
    except (EmbeddingError, ValueError) as error:
        print(f"Probe stopped: {error}")
        raise SystemExit(1) from None
