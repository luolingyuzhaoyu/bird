"""Scoring engine orchestrator for burst grouping and ranking."""

import glob
import math
import os
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable

import cv2
import numpy as np
from PIL import Image

from core.exif_reader import extract_timestamp
from core.image_loader import ALL_SUPPORTED_EXTENSIONS, load_as_cv2, load_as_pil
from core.sharpness import compute_sharpness
from core.similarity import (
    compute_cosine_similarity,
    compute_phash,
    compute_phash_distance,
    compute_ssim,
)


@dataclass
class ScoringConfig:
    similarity_threshold: float = 0.65
    time_interval_ms: float = 500.0
    weight_time: float = 0.3
    weight_ssim: float = 0.25
    weight_phash: float = 0.2
    weight_feature: float = 0.25
    ssim_center_ratio: float = 0.6


class BurstGrouper:
    """Groups images into bursts and ranks them by sharpness."""

    def __init__(
        self,
        config: ScoringConfig,
        feature_extractor: Any | None = None,
        use_strategy_system: bool = False,
    ) -> None:
        self.config = config
        self.feature_extractor = feature_extractor
        self.use_strategy_system = use_strategy_system

        # Initialize strategy registry if enabled
        if use_strategy_system:
            from core.scoring_strategy import (
                StrategyRegistry, TimeStrategy, SSIMStrategy,
                PHashStrategy, FeatureStrategy
            )
            StrategyRegistry.clear()
            StrategyRegistry.register("time", TimeStrategy(config.time_interval_ms), config.weight_time)
            StrategyRegistry.register("ssim", SSIMStrategy(config.ssim_center_ratio), config.weight_ssim)
            StrategyRegistry.register("phash", PHashStrategy(), config.weight_phash)
            StrategyRegistry.register("feature", FeatureStrategy(), config.weight_feature)

    def scan_folder(self, path: str) -> list[str]:
        """Glob for supported image files, sorted by filename."""
        results: list[str] = []
        for ext_with_dot in ALL_SUPPORTED_EXTENSIONS:
            ext = ext_with_dot.lstrip(".")
            pattern = os.path.join(path, f"*.{ext}")
            results.extend(glob.glob(pattern))
            results.extend(glob.glob(pattern.upper()))
        # Deduplicate (on case-insensitive filesystems) and sort by basename
        seen: set[str] = set()
        unique: list[str] = []
        for p in results:
            norm = os.path.normcase(os.path.abspath(p))
            if norm not in seen:
                seen.add(norm)
                unique.append(os.path.abspath(p))
        unique.sort(key=lambda p: os.path.basename(p).lower())
        return unique

    def extract_all_metadata(
        self,
        paths: list[str],
        progress_cb: Callable[[int, int, str], None] | None = None,
    ) -> dict[str, dict]:
        """Extract timestamp, phash, and features for each image."""
        meta: dict[str, dict] = {}
        total = len(paths)
        for i, p in enumerate(paths):
            timestamp = extract_timestamp(p)
            img = load_as_pil(p)
            phash = compute_phash(img)
            features: np.ndarray | None = None
            if self.feature_extractor is not None:
                try:
                    features = self.feature_extractor.extract(p)
                except Exception:
                    features = None
            meta[p] = {
                "timestamp": timestamp,
                "phash": phash,
                "features": features,
            }
            if progress_cb is not None:
                progress_cb(i + 1, total, os.path.basename(p))
        return meta

    def compute_pair_score(
        self, path_a: str, path_b: str, meta: dict[str, dict]
    ) -> float:
        """Compute weighted similarity score between two images."""
        # Use strategy system if enabled
        if self.use_strategy_system:
            from core.scoring_strategy import StrategyRegistry
            return StrategyRegistry.compute_combined_score(
                path_a, path_b, meta[path_a], meta[path_b]
            )

        # Legacy scoring logic
        cfg = self.config
        ma, mb = meta[path_a], meta[path_b]

        delta: float = abs(
            (ma["timestamp"] - mb["timestamp"]).total_seconds() * 1000.0
        )
        time_score = math.exp(-delta / cfg.time_interval_ms)

        img_a = load_as_cv2(path_a)
        img_b = load_as_cv2(path_b)
        ssim_score = compute_ssim(img_a, img_b, center_ratio=cfg.ssim_center_ratio)

        phash_score = 1.0 - compute_phash_distance(ma["phash"], mb["phash"])

        has_features = (
            ma["features"] is not None and mb["features"] is not None
        )
        if has_features:
            feature_score = compute_cosine_similarity(
                ma["features"], mb["features"]
            )
            weights = (cfg.weight_time, cfg.weight_ssim, cfg.weight_phash, cfg.weight_feature)
            scores = (time_score, ssim_score, phash_score, feature_score)
        else:
            weights = (cfg.weight_time, cfg.weight_ssim, cfg.weight_phash)
            scores = (time_score, ssim_score, phash_score)

        weight_sum = sum(weights)
        return sum(w * s for w, s in zip(weights, scores)) / weight_sum

    def group_images(
        self,
        paths: list[str],
        meta: dict[str, dict],
        progress_cb: Callable[[int, int], None] | None = None,
    ) -> list[list[str]]:
        """Sequential greedy grouping by pair score against threshold."""
        if not paths:
            return []

        sorted_paths = sorted(paths, key=lambda p: meta[p]["timestamp"])
        groups: list[list[str]] = [[sorted_paths[0]]]
        total = len(sorted_paths)

        for i in range(1, total):
            current = sorted_paths[i]
            last_in_group = groups[-1][-1]
            score = self.compute_pair_score(last_in_group, current, meta)

            if score >= self.config.similarity_threshold:
                groups[-1].append(current)
            else:
                groups.append([current])

            if progress_cb is not None:
                progress_cb(i, total)

        return groups

    def rank_sharpness(
        self, group: list[str]
    ) -> list[tuple[str, float, bool]]:
        """Rank images in a group by sharpness, descending."""
        scored: list[tuple[str, float]] = []
        for p in group:
            scored.append((p, compute_sharpness(p)))
        scored.sort(key=lambda x: x[1], reverse=True)

        best = scored[0][1] if scored else 0.0
        return [(p, s, s == best) for p, s in scored]
