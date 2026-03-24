"""Image sharpness estimation via Laplacian variance."""

import cv2

from core.image_loader import load_as_cv2


def compute_sharpness(img_path: str) -> float:
    """Compute sharpness score for an image using Laplacian variance.

    Args:
        img_path: Path to the image file.

    Returns:
        Variance of the Laplacian (higher = sharper).
    """
    img = load_as_cv2(img_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())
