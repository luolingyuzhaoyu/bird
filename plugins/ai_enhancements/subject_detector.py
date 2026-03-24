"""Subject detection using YOLO."""

import numpy as np
from core.scoring_strategy import ScoringStrategy


class SubjectDetectionStrategy(ScoringStrategy):
    """Detect main subject in images."""

    def __init__(self, model_path: str = "resources/yolov8n.onnx"):
        self.model_path = model_path
        self.session = None
        self._load_model()

    def _load_model(self):
        """Load YOLO model."""
        try:
            import onnxruntime as ort
            self.session = ort.InferenceSession(self.model_path)
        except Exception:
            self.session = None

    def _detect_subject(self, image_path: str) -> dict:
        """Detect subject and return bounding box."""
        if self.session is None:
            return {"confidence": 0.0, "bbox": None}

        try:
            from core.image_loader import load_as_cv2
            import cv2

            img = load_as_cv2(image_path)
            h, w = img.shape[:2]

            # Resize for YOLO
            input_img = cv2.resize(img, (640, 640))
            input_img = input_img.astype(np.float32) / 255.0
            input_img = np.transpose(input_img, (2, 0, 1))
            input_img = np.expand_dims(input_img, axis=0)

            outputs = self.session.run(None, {"images": input_img})

            # Parse detections (simplified)
            if len(outputs[0]) > 0:
                detection = outputs[0][0]
                confidence = float(detection[4])
                bbox = detection[:4]
                return {"confidence": confidence, "bbox": bbox}

            return {"confidence": 0.0, "bbox": None}
        except Exception:
            return {"confidence": 0.0, "bbox": None}

    def compute_score(self, path_a, path_b, meta_a, meta_b, **kwargs) -> float:
        """Compare subject detection confidence."""
        det_a = self._detect_subject(path_a)
        det_b = self._detect_subject(path_b)

        conf_a = det_a["confidence"]
        conf_b = det_b["confidence"]

        return 1.0 - abs(conf_a - conf_b)

    def get_name(self) -> str:
        return "主体检测"
