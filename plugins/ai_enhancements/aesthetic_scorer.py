"""Aesthetic scoring using NIMA model."""

import numpy as np
from core.scoring_strategy import ScoringStrategy


class AestheticStrategy(ScoringStrategy):
    """Aesthetic quality scoring strategy."""

    def __init__(self, model_path: str = "resources/nima_model.onnx"):
        self.model_path = model_path
        self.session = None
        self._load_model()

    def _load_model(self):
        """Load ONNX model."""
        try:
            import onnxruntime as ort
            self.session = ort.InferenceSession(self.model_path)
        except Exception:
            self.session = None

    def _predict_aesthetic_score(self, image_path: str) -> float:
        """Predict aesthetic score for single image."""
        if self.session is None:
            return 0.5

        try:
            from core.image_loader import load_as_pil
            import cv2

            img = load_as_pil(image_path)
            img = img.resize((224, 224))
            img_array = np.array(img).astype(np.float32) / 255.0
            img_array = np.transpose(img_array, (2, 0, 1))
            img_array = np.expand_dims(img_array, axis=0)

            outputs = self.session.run(None, {"input": img_array})
            score = float(outputs[0][0])
            return min(max(score / 10.0, 0.0), 1.0)
        except Exception:
            return 0.5

    def compute_score(self, path_a, path_b, meta_a, meta_b, **kwargs) -> float:
        """Compare aesthetic quality of two images."""
        score_a = self._predict_aesthetic_score(path_a)
        score_b = self._predict_aesthetic_score(path_b)
        return 1.0 - abs(score_a - score_b)

    def get_name(self) -> str:
        return "美学评分"
