"""Unified image loader supporting both regular and RAW formats."""

import os
import numpy as np
from PIL import Image

# Try importing rawpy for RAW file support
try:
    import rawpy
    HAS_RAWPY = True
except ImportError:
    HAS_RAWPY = False

# Extensions that Pillow can handle natively
_PILLOW_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tiff", ".tif", ".bmp", ".webp"}

# RAW extensions that need special handling
_RAW_EXTENSIONS = {
    ".cr2", ".cr3", ".nef", ".arw", ".orf", ".raf",
    ".rw2", ".dng", ".pef", ".srw", ".x3f", ".3fr",
    ".mef", ".mrw", ".nrw", ".rwl", ".sr2", ".srf",
}

ALL_SUPPORTED_EXTENSIONS = _PILLOW_EXTENSIONS | _RAW_EXTENSIONS


def is_supported(path: str) -> bool:
    ext = os.path.splitext(path)[1].lower()
    return ext in ALL_SUPPORTED_EXTENSIONS


def load_as_pil(path: str) -> Image.Image:
    """Load any supported image as a PIL RGB Image."""
    ext = os.path.splitext(path)[1].lower()

    if ext in _PILLOW_EXTENSIONS:
        img = Image.open(path)
        img.load()
        return img.convert("RGB")

    if ext in _RAW_EXTENSIONS:
        if HAS_RAWPY:
            with rawpy.imread(path) as raw:
                rgb = raw.postprocess(use_camera_wb=True, half_size=True)
            return Image.fromarray(rgb)
        else:
            # Try Pillow anyway (works for some DNG files)
            try:
                img = Image.open(path)
                img.load()
                return img.convert("RGB")
            except Exception:
                raise RuntimeError(
                    f"无法读取 RAW 文件 {path}，请安装 rawpy: pip install rawpy"
                )

    raise ValueError(f"不支持的文件格式: {ext}")


def load_as_cv2(path: str) -> np.ndarray:
    """Load any supported image as a BGR numpy array (OpenCV format)."""
    import cv2

    ext = os.path.splitext(path)[1].lower()

    if ext in _PILLOW_EXTENSIONS:
        img = cv2.imread(path)
        if img is not None:
            return img
        # Fallback to PIL -> cv2
        pil_img = load_as_pil(path)
        rgb = np.array(pil_img)
        return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

    # RAW files: load via PIL then convert
    pil_img = load_as_pil(path)
    rgb = np.array(pil_img)
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
