"""ONNX model management: path resolution, availability check, download."""

import os
import urllib.request
from typing import Callable, Optional

FEATURE_MODEL_FILENAME = "mobilenetv3_small.onnx"
FEATURE_MODEL_URL = (
    "https://github.com/onnx/models/raw/main/validated/vision/classification/"
    "mobilenet/model/mobilenetv3-small-100_224_1.0_float.onnx"
)
BIRD_DETECTOR_MODEL_FILENAME = "yolo11n.onnx"
BIRD_DETECTOR_MODEL_URL = (
    "https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo11n.onnx"
)

_RESOURCES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "resources")


def get_model_path() -> str:
    """Return the expected local path for the ONNX model."""
    return os.path.join(_RESOURCES_DIR, FEATURE_MODEL_FILENAME)


def get_bird_detector_model_path() -> str:
    """Return the expected local path for the bird detector model."""
    return os.path.join(_RESOURCES_DIR, BIRD_DETECTOR_MODEL_FILENAME)


def is_model_available() -> bool:
    """Check whether the model file exists on disk."""
    return os.path.isfile(get_model_path())


def is_bird_detector_available() -> bool:
    """Check whether the bird detector model exists on disk."""
    return os.path.isfile(get_bird_detector_model_path())


def download_model(
    progress_cb: Optional[Callable[[int, int], None]] = None,
) -> str:
    """Download the feature-extraction model."""
    return _download_to_path(FEATURE_MODEL_URL, get_model_path(), progress_cb)


def download_bird_detector_model(
    progress_cb: Optional[Callable[[int, int], None]] = None,
) -> str:
    """Download the bird detector model."""
    return _download_to_path(
        BIRD_DETECTOR_MODEL_URL,
        get_bird_detector_model_path(),
        progress_cb,
    )


def _download_to_path(
    url: str,
    dest: str,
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

    req = urllib.request.Request(url, headers={"User-Agent": "BirdBurst-Studio"})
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
