import hashlib
from pathlib import Path


ARTIFACTS = {
    "intfloat/multilingual-e5-small": {
        "tokenizer.json": (17082730, "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39"),
        "model_qint8_avx512_vnni.onnx": (118346824, "dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88"),
    },
    "intfloat/multilingual-e5-base": {
        "tokenizer.json": (17082660, "62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626"),
        "model_qint8_avx512_vnni.onnx": (278686411, "2523551878658b305550d8759443822dbfda9ed9c8012ef2c354ba2c5b9de503"),
    },
    "BAAI/bge-m3": {
        "tokenizer.json": (17082821, "6710678b12670bc442b99edc952c4d996ae309a7020c1fa0096dd245c2faf790"),
        "model.onnx": (724923, "f84251230831afb359ab26d9fd37d5936d4d9bb5d1d5410e66442f630f24435b"),
        "Constant_7_attr__value": (65552, "cdf16f72c5d07b36484056e601ed9687f78477e5d85cee85a34f2406b7fb5906"),
        "model.onnx_data": (2266820608, "1eebfb28493f67bba03ce0ef64bfdc7fc5a3bd9d7493f818bb1d78cd798416b4"),
    },
}


def validate_artifact(path: Path, expected_size: int, digest: str) -> None:
    if path.stat().st_size != expected_size:
        raise ValueError(f"Size mismatch: {path.name}")
    with path.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != digest:
            raise ValueError(f"SHA-256 mismatch: {path.name}")
