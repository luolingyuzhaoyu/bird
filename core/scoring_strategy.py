"""Pluggable scoring strategy system."""

from abc import ABC, abstractmethod
import math


class ScoringStrategy(ABC):
    """Base class for scoring strategies."""

    @abstractmethod
    def compute_score(
        self,
        path_a: str,
        path_b: str,
        meta_a: dict,
        meta_b: dict,
        **kwargs
    ) -> float:
        """Compute similarity score between two images.

        Returns:
            float: Score in range [0, 1], higher means more similar
        """
        pass

    @abstractmethod
    def get_name(self) -> str:
        """Return strategy name for display."""
        pass


class TimeStrategy(ScoringStrategy):
    """Time interval based scoring."""

    def __init__(self, interval_ms: float = 500.0):
        self.interval_ms = interval_ms

    def compute_score(self, path_a, path_b, meta_a, meta_b, **kwargs) -> float:
        delta = abs((meta_a["timestamp"] - meta_b["timestamp"]).total_seconds() * 1000.0)
        return math.exp(-delta / self.interval_ms)

    def get_name(self) -> str:
        return "时间间隔"


class SSIMStrategy(ScoringStrategy):
    """SSIM based scoring."""

    def __init__(self, center_ratio: float = 0.6):
        self.center_ratio = center_ratio

    def compute_score(self, path_a, path_b, meta_a, meta_b, **kwargs) -> float:
        from core.image_loader import load_as_cv2
        from core.roi_utils import crop_cv2_image
        from core.similarity import compute_ssim

        img_a = load_as_cv2(path_a)
        img_b = load_as_cv2(path_b)
        bbox_a = meta_a.get("bird_bbox")
        bbox_b = meta_b.get("bird_bbox")
        if bbox_a is not None and bbox_b is not None:
            img_a = crop_cv2_image(img_a, bbox_a)
            img_b = crop_cv2_image(img_b, bbox_b)
            return compute_ssim(img_a, img_b, center_ratio=1.0)
        return compute_ssim(img_a, img_b, center_ratio=self.center_ratio)

    def get_name(self) -> str:
        return "结构相似度"


class PHashStrategy(ScoringStrategy):
    """Perceptual hash based scoring."""

    def compute_score(self, path_a, path_b, meta_a, meta_b, **kwargs) -> float:
        from core.similarity import compute_phash_distance
        if meta_a.get("roi_phash") is not None and meta_b.get("roi_phash") is not None:
            return 1.0 - compute_phash_distance(meta_a["roi_phash"], meta_b["roi_phash"])
        return 1.0 - compute_phash_distance(
            meta_a["phash"],
            meta_b["phash"],
        )

    def get_name(self) -> str:
        return "感知哈希"


class FeatureStrategy(ScoringStrategy):
    """Deep feature based scoring."""

    def compute_score(self, path_a, path_b, meta_a, meta_b, **kwargs) -> float:
        from core.similarity import compute_cosine_similarity

        if meta_a.get("roi_features") is not None and meta_b.get("roi_features") is not None:
            feat_a = meta_a["roi_features"]
            feat_b = meta_b["roi_features"]
        else:
            feat_a = meta_a.get("features")
            feat_b = meta_b.get("features")
        if feat_a is None or feat_b is None:
            return 0.0
        return compute_cosine_similarity(feat_a, feat_b)

    def get_name(self) -> str:
        return "深度特征"


class StrategyRegistry:
    """Registry for managing scoring strategies."""

    _strategies: dict[str, tuple[ScoringStrategy, float]] = {}

    @classmethod
    def register(cls, key: str, strategy: ScoringStrategy, weight: float):
        """Register a strategy with its weight."""
        cls._strategies[key] = (strategy, weight)

    @classmethod
    def unregister(cls, key: str):
        """Remove a strategy."""
        cls._strategies.pop(key, None)

    @classmethod
    def get_all(cls) -> dict[str, tuple[ScoringStrategy, float]]:
        """Get all registered strategies."""
        return cls._strategies.copy()

    @classmethod
    def clear(cls):
        """Clear all strategies."""
        cls._strategies.clear()

    @classmethod
    def compute_combined_score(
        cls,
        path_a: str,
        path_b: str,
        meta_a: dict,
        meta_b: dict,
        **kwargs
    ) -> float:
        """Compute weighted combined score from all strategies."""
        if not cls._strategies:
            return 0.0

        total_weight = sum(w for _, w in cls._strategies.values())
        weighted_sum = 0.0

        for strategy, weight in cls._strategies.values():
            score = strategy.compute_score(path_a, path_b, meta_a, meta_b, **kwargs)
            weighted_sum += score * weight

        return weighted_sum / total_weight
