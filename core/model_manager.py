"""ONNX model management: path resolution, availability check, download."""

import os
import urllib.request
from typing import Callable, Optional

MODEL_FILENAME = "mobilenetv3_small.onnx"
MODEL_URL = (
    "https://github.com/onnx/models/raw/main/validated/vision/classification/"
    "mobilenet/model/mobilenetv3-small-100_224_1.0_float.onnx"
)

_RESOURCES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "resources")


def get_model_path() -> str:
    """Return the expected local path for the ONNX model."""
    return os.path.join(_RESOURCES_DIR, MODEL_FILENAME)


def is_model_available() -> bool:
    """Check whether the model file exists on disk."""
    return os.path.isfile(get_model_path())


def download_model(
    progress_cb: Optional[Callable[[int, int], None]] = None,
) -> str:
    """Download the ONNX model to the resources directory.

    Args:
        progress_cb: Optional callback called with (bytes_downloaded, total_bytes).
                     total_bytes is -1 if the server does not provide Content-Length.

    Returns:
        Path to the downloaded model file.

    Raises:
        urllib.error.URLError: On network failure.
    """
    os.makedirs(_RESOURCES_DIR, exist_ok=True)
    dest = get_model_path()

    req = urllib.request.Request(MODEL_URL)
    with urllib.request.urlopen(req) as response:
        total = int(response.headers.get("Content-Length", -1))
        downloaded = 0
        chunk_size = 8192

        with open(dest, "wb") as f:
            while True:
                chunk = response.read(chunk_size)
                if not chunk:
                    break
                f.write(chunk)
                downloaded += len(chunk)
                if progress_cb is not None:
                    progress_cb(downloaded, total)

    return dest
