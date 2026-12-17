from collections.abc import Sequence
from typing import Protocol, TypeAlias

Embedding: TypeAlias = list[float]


class EmbeddingError(RuntimeError):
    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class EmbeddingProvider(Protocol):
    """Application contract independent of the provider's wire format."""

    @property
    def model_id(self) -> str:
        """Return the model identifier to associate with generated vectors."""
        ...

    async def embed(self, text: str) -> Embedding:
        """Embed a single text."""
        ...

    async def embed_batch(self, texts: Sequence[str]) -> list[Embedding]:
        """Embed texts in input order, using single requests if needed."""
        ...
