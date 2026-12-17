import asyncio
import json
import os
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from threading import Lock

import numpy as np

from app.services.embeddings.local_artifacts import ARTIFACTS, validate_artifact
from app.services.embeddings.provider import EmbeddingError


@dataclass(frozen=True)
class LocalModel:
    model_id: str
    revision: str
    dimension: int
    filename: str
    pooling: str = "masked_mean"
    token_limit: int = 512
    graph_threshold: float = 0.0

    @property
    def metadata(self) -> str:
        e5 = self.pooling == "masked_mean"
        return json.dumps({
            "model_id": self.model_id, "revision": self.revision, "dimension": self.dimension,
            "artifact": self.filename, "pooling": self.pooling, "token_limit": self.token_limit,
            "normalization": "l2", "query_prefix": "query: " if e5 else "",
            "passage_prefix": "passage: " if e5 else "",
            "document_format": "Title: {title}\\n\\nAbstract: {abstract}",
        }, sort_keys=True)


MODELS = {
    "e5-small": LocalModel("intfloat/multilingual-e5-small", "614241f622f53c4eeff9890bdc4f31cfecc418b3",
                          384, "model_qint8_avx512_vnni.onnx", graph_threshold=0.86),
    "e5-base": LocalModel("intfloat/multilingual-e5-base", "d128750597153bb5987e10b1c3493a34e5a4502a",
                         768, "model_qint8_avx512_vnni.onnx"),
    "bge-m3": LocalModel("BAAI/bge-m3", "5617a9f61b028005a4858fdac845db406aefb181",
                        1024, "model.onnx", "cls", 512),
}


class LocalProvider:
    def __init__(self, model: LocalModel, root: Path, threads: int) -> None:
        try:
            import onnxruntime as ort
            from tokenizers import Tokenizer
        except ImportError as error:
            raise EmbeddingError("Install requirements-local.txt for local inference") from error

        self.model_id = model.model_id
        self.dimension = model.dimension
        self.metadata = model.metadata
        self.model = model
        self.lock = Lock()
        directory = root / model.model_id / model.revision
        try:
            for name, (size, digest) in ARTIFACTS[model.model_id].items():
                validate_artifact(directory / name, size, digest)
        except (OSError, ValueError) as error:
            raise EmbeddingError(f"Local model files could not be verified: {error}") from error
        os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
        try:
            self.tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
            self.tokenizer.enable_truncation(max_length=model.token_limit)
            self.tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
            options = ort.SessionOptions()
            options.intra_op_num_threads = threads
            options.inter_op_num_threads = 1
            self.session = ort.InferenceSession(
                str(directory / model.filename), sess_options=options, providers=["CPUExecutionProvider"],
            )
        except Exception as error:
            raise EmbeddingError(f"Local model could not initialize: {error}") from error
        self.inputs = [item.name for item in self.session.get_inputs()]
        self.output = next(
            (item.name for item in self.session.get_outputs() if len(item.shape) == 3), None,
        )
        if self.output is None:
            raise EmbeddingError("Local model did not expose token hidden states")

    def encode(self, texts: Sequence[str], *, query: bool) -> np.ndarray:
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)
        prefix = ("query: " if query else "passage: ") if self.model.pooling == "masked_mean" else ""
        with self.lock:
            encoded = self.tokenizer.encode_batch([prefix + text for text in texts])
            mask = np.asarray([row.attention_mask for row in encoded], dtype=np.int64)
            inputs = {
                "input_ids": np.asarray([row.ids for row in encoded], dtype=np.int64),
                "attention_mask": mask,
                "token_type_ids": np.asarray([row.type_ids for row in encoded], dtype=np.int64),
            }
            try:
                hidden = self.session.run([self.output], {name: inputs[name] for name in self.inputs})[0]
            except Exception as error:
                raise EmbeddingError("Local model inference failed") from error
        if hidden.ndim != 3 or hidden.shape != (*mask.shape, self.dimension):
            raise EmbeddingError("Unexpected local embedding shape")
        if self.model.pooling == "masked_mean":
            vectors = np.einsum("btd,bt->bd", hidden, mask.astype(np.float32)) / mask.sum(axis=1)[:, None]
        else:
            vectors = hidden[:, 0]
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        if not np.isfinite(norms).all() or np.any(norms == 0):
            raise EmbeddingError("Local embedding contains invalid values")
        return (vectors / norms).astype(np.float32)

    async def embed(self, text: str) -> list[float]:
        return (await asyncio.to_thread(self.encode, [text], query=True))[0].tolist()

    async def embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        return (await asyncio.to_thread(self.encode, texts, query=False)).tolist()
