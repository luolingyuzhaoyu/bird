"""Blur detection plugin."""

import cv2
import numpy as np
from core.scoring_strategy import ScoringStrategy


class BlurDetectionStrategy(ScoringStrategy):
    """Detect and score image blur."""

    def __init__(self, threshold: float = 100.0):
        self.threshold = threshold

    def _compute_blur_score(self, image_path: str) -> float:
        """Compute blur score using Laplacian variance."""
        try:
            from core.sharpness import compute_sharpness
            sharpness = compute_sharpness(image_path)
            return min(sharpness / 1000.0, 1.0)
        except Exception:
            return 0.5

    def compute_score(self, path_a, path_b, meta_a, meta_b, **kwargs) -> float:
        """Compare blur levels."""
        blur_a = self._compute_blur_score(path_a)
        blur_b = self._compute_blur_score(path_b)
        return 1.0 - abs(blur_a - blur_b)

    def get_name(self) -> str:
        return "模糊检测"
