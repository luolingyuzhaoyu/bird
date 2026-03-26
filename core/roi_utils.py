"""Helpers for working with detected regions of interest."""

from __future__ import annotations

from typing import TypeAlias

import numpy as np
from PIL import Image

BBox: TypeAlias = tuple[int, int, int, int]


def clip_bbox(bbox: BBox, image_size: tuple[int, int]) -> BBox:
    """Clip a bounding box to the image bounds."""
    width, height = image_size
    x1, y1, x2, y2 = bbox
    x1 = max(0, min(int(round(x1)), max(width - 1, 0)))
    y1 = max(0, min(int(round(y1)), max(height - 1, 0)))
    x2 = max(x1 + 1, min(int(round(x2)), width))
    y2 = max(y1 + 1, min(int(round(y2)), height))
    return (x1, y1, x2, y2)


def expand_bbox(
    bbox: BBox,
    image_size: tuple[int, int],
    padding_ratio: float = 0.12,
    min_size: int = 24,
) -> BBox:
    """Expand a bbox by a ratio while keeping it inside the image."""
    x1, y1, x2, y2 = clip_bbox(bbox, image_size)
    width = max(x2 - x1, 1)
    height = max(y2 - y1, 1)

    pad_x = max(int(round(width * padding_ratio)), 1)
    pad_y = max(int(round(height * padding_ratio)), 1)

    cx = (x1 + x2) / 2.0
    cy = (y1 + y2) / 2.0
    half_w = max(width / 2.0 + pad_x, min_size / 2.0)
    half_h = max(height / 2.0 + pad_y, min_size / 2.0)

    expanded = (
        int(round(cx - half_w)),
        int(round(cy - half_h)),
        int(round(cx + half_w)),
        int(round(cy + half_h)),
    )
    return clip_bbox(expanded, image_size)


def crop_pil_image(image: Image.Image, bbox: BBox) -> Image.Image:
    """Crop a PIL image using a bbox."""
    x1, y1, x2, y2 = clip_bbox(bbox, image.size)
    return image.crop((x1, y1, x2, y2))


def crop_cv2_image(image: np.ndarray, bbox: BBox) -> np.ndarray:
    """Crop a cv2-style numpy image using a bbox."""
    h, w = image.shape[:2]
    x1, y1, x2, y2 = clip_bbox(bbox, (w, h))
    return image[y1:y2, x1:x2]


def bbox_to_xywh(bbox: BBox) -> tuple[int, int, int, int]:
    """Convert x1,y1,x2,y2 into x,y,w,h."""
    x1, y1, x2, y2 = bbox
    return (x1, y1, x2 - x1, y2 - y1)
