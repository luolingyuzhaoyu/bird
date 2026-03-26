"""Image sharpness estimation via Laplacian variance."""

import cv2
import numpy as np

from core.image_loader import load_as_cv2


def compute_sharpness_array(img: np.ndarray) -> float:
    """Compute sharpness from an already loaded BGR image."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def compute_sharpness(img_path: str) -> float:
    """Compute sharpness score for an image using Laplacian variance.

    Args:
        img_path: Path to the image file.

    Returns:
        Variance of the Laplacian (higher = sharper).
    """
    img = load_as_cv2(img_path)
    return compute_sharpness_array(img)
