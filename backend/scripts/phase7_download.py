"""Download and verify the pinned public ONNX artifacts for offline inference."""

import argparse
from time import sleep

import httpx

from app.core.config import Settings
from app.services.embeddings.local import MODELS
from app.services.embeddings.local_artifacts import ARTIFACTS, validate_artifact


def download(client, url, path, expected_size, digest):
    pending = path.with_suffix(path.suffix + ".part")
    failures = 0
    while (offset := pending.stat().st_size if pending.exists() else 0) < expected_size:
        try:
            with client.stream(
                "GET", url, params={"download": "true", "offset": offset},
                headers={"Range": f"bytes={offset}-", "Accept-Encoding": "identity"},
            ) as response:
                response.raise_for_status()
                content_range = response.headers.get("Content-Range", "")
                if offset and (response.status_code != 206 or not content_range.startswith(f"bytes {offset}-")):
                    raise ValueError(f"Host did not resume {path.name} at byte {offset}")
                with pending.open("ab") as file:
                    for chunk in response.iter_raw(1024 * 1024):
                        file.write(chunk)
            if pending.stat().st_size <= offset:
                raise ValueError(f"Model download did not advance: {path.name}")
            failures = 0
        except httpx.TransportError:
            failures += 1
            if failures >= 3:
                raise
            sleep(2 ** failures)
    validate_artifact(pending, expected_size, digest)
    pending.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=MODELS, default="e5-small")
    args = parser.parse_args()
    model = MODELS[args.model]
    destination = Settings().local_model_root / model.model_id / model.revision
    destination.mkdir(parents=True, exist_ok=True)
    try:
        with httpx.Client(follow_redirects=True, timeout=45) as client:
            for name, (size, digest) in ARTIFACTS[model.model_id].items():
                path = destination / name
                if not path.is_file():
                    url = f"https://huggingface.co/{model.model_id}/resolve/{model.revision}/onnx/{name}"
                    download(client, url, path, size, digest)
                validate_artifact(path, size, digest)
                print(f"{path} ({size:,} bytes)", flush=True)
    except (httpx.HTTPError, OSError, ValueError) as error:
        parser.exit(1, f"Model download stopped: {type(error).__name__}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
