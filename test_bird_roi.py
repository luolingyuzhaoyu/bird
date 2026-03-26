"""Targeted checks for bird ROI grouping helpers."""

import os
import sys

import numpy as np

os.environ["BIRDBURST_SKIP_MODEL_PROMPTS"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.bird_detector import BirdDetector
from core.roi_utils import expand_bbox
from engine import BurstGrouper, ScoringConfig


print("=" * 60)
print("Bird ROI checks")
print("=" * 60)

try:
    bbox = expand_bbox((20, 30, 80, 90), (100, 120), padding_ratio=0.2)
    assert bbox[0] >= 0 and bbox[1] >= 0
    assert bbox[2] <= 100 and bbox[3] <= 120
    print("[OK] ROI expansion stays inside the image")
except Exception as e:
    print(f"[FAIL] ROI expansion check failed: {e}")

try:
    detector = BirdDetector.__new__(BirdDetector)
    detector.confidence_threshold = 0.25
    detector.iou_threshold = 0.45

    rows = np.zeros((2, 84), dtype=np.float32)
    rows[0, :4] = [320, 240, 120, 160]
    rows[0, 4 + 14] = 0.91
    rows[1, :4] = [100, 100, 30, 30]
    rows[1, 4 + 14] = 0.20

    detections = detector._decode_yolo_rows(
        rows=rows,
        image_size=(640, 480),
        scale=1.0,
        pad_x=0.0,
        pad_y=0.0,
    )
    assert len(detections) == 1
    assert detections[0].confidence > 0.9
    print("[OK] YOLO bird-row decoding keeps high-confidence bird detections")
except Exception as e:
    print(f"[FAIL] Detector decode check failed: {e}")

try:
    grouper = BurstGrouper(ScoringConfig())
    ranked = grouper.rank_sharpness(
        ["a.jpg", "b.jpg"],
        {
            "a.jpg": {"sharpness": 5.0, "roi_sharpness": 80.0},
            "b.jpg": {"sharpness": 50.0, "roi_sharpness": 20.0},
        },
    )
    assert ranked[0][0] == "a.jpg"
    print("[OK] ROI sharpness is preferred during best-frame ranking")
except Exception as e:
    print(f"[FAIL] ROI sharpness ranking check failed: {e}")

print("=" * 60)
print("Bird ROI checks complete")
print("=" * 60)
