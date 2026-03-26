"""Bird detection based on a COCO-trained YOLO ONNX model."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

from core.roi_utils import BBox, clip_bbox

COCO_BIRD_CLASS_ID = 14


@dataclass(frozen=True)
class BirdDetection:
    """A single detected bird region."""

    bbox: BBox
    confidence: float
    class_id: int = COCO_BIRD_CLASS_ID

    @property
    def area(self) -> int:
        x1, y1, x2, y2 = self.bbox
        return max(0, x2 - x1) * max(0, y2 - y1)


class BirdDetector:
    """Run bird detection using a YOLO-style ONNX model."""

    def __init__(
        self,
        model_path: str,
        confidence_threshold: float = 0.25,
        iou_threshold: float = 0.45,
    ) -> None:
        self.session = ort.InferenceSession(
            model_path,
            providers=["CPUExecutionProvider"],
        )
        self.input_name = self.session.get_inputs()[0].name
        input_shape = self.session.get_inputs()[0].shape
        self.input_height = self._resolve_dim(input_shape[2], default=640)
        self.input_width = self._resolve_dim(input_shape[3], default=640)
        self.confidence_threshold = confidence_threshold
        self.iou_threshold = iou_threshold

    @staticmethod
    def _resolve_dim(value: object, default: int) -> int:
        return value if isinstance(value, int) and value > 0 else default

    def detect_image(self, image: Image.Image) -> BirdDetection | None:
        """Detect the primary bird in an image."""
        if image.mode != "RGB":
            image = image.convert("RGB")

        tensor, scale, pad_x, pad_y = self._preprocess(image)
        outputs = self.session.run(None, {self.input_name: tensor})
        detections = self._decode_predictions(
            outputs,
            image.size,
            scale,
            pad_x,
            pad_y,
        )
        if not detections:
            return None
        return max(detections, key=lambda det: (det.area, det.confidence))

    def _preprocess(
        self,
        image: Image.Image,
    ) -> tuple[np.ndarray, float, float, float]:
        orig_w, orig_h = image.size
        scale = min(self.input_width / orig_w, self.input_height / orig_h)
        resized_w = max(1, int(round(orig_w * scale)))
        resized_h = max(1, int(round(orig_h * scale)))
        pad_x = (self.input_width - resized_w) / 2.0
        pad_y = (self.input_height - resized_h) / 2.0

        resized = image.resize((resized_w, resized_h), Image.BILINEAR)
        canvas = Image.new("RGB", (self.input_width, self.input_height), (114, 114, 114))
        canvas.paste(resized, (int(round(pad_x)), int(round(pad_y))))

        arr = np.asarray(canvas, dtype=np.float32) / 255.0
        arr = np.transpose(arr, (2, 0, 1))
        return np.expand_dims(arr, axis=0), scale, pad_x, pad_y

    def _decode_predictions(
        self,
        outputs: list[np.ndarray],
        image_size: tuple[int, int],
        scale: float,
        pad_x: float,
        pad_y: float,
    ) -> list[BirdDetection]:
        if not outputs:
            return []

        preds = np.asarray(outputs[0])
        if preds.ndim == 3:
            preds = preds[0]
        if preds.ndim != 2:
            return []

        if preds.shape[0] <= 128 and preds.shape[1] > preds.shape[0]:
            preds = preds.T

        if preds.shape[1] >= COCO_BIRD_CLASS_ID + 5:
            return self._decode_yolo_rows(preds, image_size, scale, pad_x, pad_y)
        if preds.shape[1] >= 6:
            return self._decode_end_to_end_rows(preds, image_size, scale, pad_x, pad_y)
        return []

    def _decode_yolo_rows(
        self,
        rows: np.ndarray,
        image_size: tuple[int, int],
        scale: float,
        pad_x: float,
        pad_y: float,
    ) -> list[BirdDetection]:
        boxes_xywh: list[list[float]] = []
        scores: list[float] = []
        detections: list[BirdDetection] = []

        for row in rows:
            score = float(row[4 + COCO_BIRD_CLASS_ID])
            if score < self.confidence_threshold:
                continue

            cx, cy, width, height = [float(v) for v in row[:4]]
            x1 = (cx - width / 2.0 - pad_x) / scale
            y1 = (cy - height / 2.0 - pad_y) / scale
            x2 = (cx + width / 2.0 - pad_x) / scale
            y2 = (cy + height / 2.0 - pad_y) / scale
            bbox = clip_bbox((int(x1), int(y1), int(x2), int(y2)), image_size)
            if bbox[2] <= bbox[0] or bbox[3] <= bbox[1]:
                continue

            detections.append(BirdDetection(bbox=bbox, confidence=score))
            boxes_xywh.append([bbox[0], bbox[1], bbox[2] - bbox[0], bbox[3] - bbox[1]])
            scores.append(score)

        return self._nms(detections, boxes_xywh, scores)

    def _decode_end_to_end_rows(
        self,
        rows: np.ndarray,
        image_size: tuple[int, int],
        scale: float,
        pad_x: float,
        pad_y: float,
    ) -> list[BirdDetection]:
        detections: list[BirdDetection] = []
        for row in rows:
            score = float(row[4])
            class_id = int(round(float(row[5])))
            if class_id != COCO_BIRD_CLASS_ID or score < self.confidence_threshold:
                continue

            x1 = (float(row[0]) - pad_x) / scale
            y1 = (float(row[1]) - pad_y) / scale
            x2 = (float(row[2]) - pad_x) / scale
            y2 = (float(row[3]) - pad_y) / scale
            bbox = clip_bbox((int(x1), int(y1), int(x2), int(y2)), image_size)
            if bbox[2] <= bbox[0] or bbox[3] <= bbox[1]:
                continue
            detections.append(BirdDetection(bbox=bbox, confidence=score))
        return detections

    def _nms(
        self,
        detections: list[BirdDetection],
        boxes_xywh: list[list[float]],
        scores: list[float],
    ) -> list[BirdDetection]:
        if not detections:
            return []

        kept = cv2.dnn.NMSBoxes(
            bboxes=boxes_xywh,
            scores=scores,
            score_threshold=self.confidence_threshold,
            nms_threshold=self.iou_threshold,
        )
        if kept is None or len(kept) == 0:
            return []

        flat_indices: list[int] = []
        for idx in kept:
            if isinstance(idx, Iterable) and not isinstance(idx, (str, bytes)):
                flat_indices.append(int(list(idx)[0]))
            else:
                flat_indices.append(int(idx))
        return [detections[i] for i in flat_indices]
