"""Image similarity metrics: SSIM, pHash, cosine similarity."""

import numpy as np
import cv2
import imagehash
from PIL import Image
from skimage.metrics import structural_similarity


def compute_ssim(img_a: np.ndarray, img_b: np.ndarray, center_ratio: float = 0.6) -> float:
    """Compute SSIM on the center-cropped region of two numpy arrays.

    Args:
        img_a: Image array (H, W) or (H, W, C).
        img_b: Image array with same shape as img_a.
        center_ratio: Fraction of each dimension to keep (0-1).

    Returns:
        SSIM score in range [0, 1].
    """
    def _center_crop(img: np.ndarray) -> np.ndarray:
        h, w = img.shape[:2]
        ch, cw = int(h * center_ratio), int(w * center_ratio)
        y0, x0 = (h - ch) // 2, (w - cw) // 2
        return img[y0:y0 + ch, x0:x0 + cw]

    def _to_gray(img: np.ndarray) -> np.ndarray:
        if img.ndim == 3:
            # Standard luminance weights
            return np.dot(img[..., :3], [0.2989, 0.5870, 0.1140]).astype(img.dtype)
        return img

    a = _to_gray(_center_crop(img_a))
    b = _to_gray(_center_crop(img_b))

    if a.shape != b.shape:
        target_h = max(8, min(a.shape[0], b.shape[0]))
        target_w = max(8, min(a.shape[1], b.shape[1]))
        a = cv2.resize(a, (target_w, target_h), interpolation=cv2.INTER_AREA)
        b = cv2.resize(b, (target_w, target_h), interpolation=cv2.INTER_AREA)

    data_min = min(float(a.min()), float(b.min()))
    data_max = max(float(a.max()), float(b.max()))
    data_range = max(data_max - data_min, 1.0)
    return float(structural_similarity(a, b, data_range=data_range))


def compute_phash(img: Image.Image) -> imagehash.ImageHash:
    """Compute perceptual hash of a PIL Image."""
    return imagehash.phash(img)


def compute_phash_distance(hash_a: imagehash.ImageHash, hash_b: imagehash.ImageHash) -> float:
    """Hamming distance between two perceptual hashes, normalized to [0, 1]."""
    return float(hash_a - hash_b) / 64.0


def compute_cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """Cosine similarity between two vectors, returned in [0, 1]."""
    norm_a = np.linalg.norm(vec_a)
    norm_b = np.linalg.norm(vec_b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(vec_a, vec_b) / (norm_a * norm_b))
