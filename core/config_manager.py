"""Configuration preset manager."""

import os
import yaml
from pathlib import Path
from dataclasses import dataclass


@dataclass
class ScoringConfig:
    """Scoring configuration (duplicate to avoid circular import)."""
    similarity_threshold: float = 0.65
    time_interval_ms: float = 500.0
    weight_time: float = 0.3
    weight_ssim: float = 0.25
    weight_phash: float = 0.2
    weight_feature: float = 0.25
    ssim_center_ratio: float = 0.6


class ConfigManager:
    """Manage configuration presets."""

    def __init__(self, config_dir: str = "config"):
        self.config_dir = Path(config_dir)
        self.presets_dir = self.config_dir / "presets"
        self.user_config_path = self.config_dir / "user_config.yaml"

    def load_preset(self, name: str) -> ScoringConfig:
        """Load a preset by name."""
        preset_path = self.presets_dir / f"{name}.yaml"
        if not preset_path.exists():
            raise FileNotFoundError(f"Preset not found: {name}")

        with open(preset_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        return ScoringConfig(
            similarity_threshold=data.get("similarity_threshold", 0.65),
            time_interval_ms=data.get("time_interval_ms", 500.0),
            weight_time=data.get("weight_time", 0.3),
            weight_ssim=data.get("weight_ssim", 0.25),
            weight_phash=data.get("weight_phash", 0.2),
            weight_feature=data.get("weight_feature", 0.25),
            ssim_center_ratio=data.get("ssim_center_ratio", 0.6),
        )

    def save_preset(self, name: str, config: ScoringConfig, description: str = ""):
        """Save current config as a preset."""
        self.presets_dir.mkdir(parents=True, exist_ok=True)
        preset_path = self.presets_dir / f"{name}.yaml"

        data = {
            "name": name,
            "description": description,
            "similarity_threshold": config.similarity_threshold,
            "time_interval_ms": config.time_interval_ms,
            "weight_time": config.weight_time,
            "weight_ssim": config.weight_ssim,
            "weight_phash": config.weight_phash,
            "weight_feature": config.weight_feature,
            "ssim_center_ratio": config.ssim_center_ratio,
        }

        with open(preset_path, "w", encoding="utf-8") as f:
            yaml.dump(data, f, allow_unicode=True, default_flow_style=False)

    def list_presets(self) -> list[dict]:
        """List all available presets."""
        if not self.presets_dir.exists():
            return []

        presets = []
        for file in self.presets_dir.glob("*.yaml"):
            with open(file, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                presets.append({
                    "key": file.stem,
                    "name": data.get("name", file.stem),
                    "description": data.get("description", ""),
                })
        return presets

    def load_default(self) -> ScoringConfig:
        """Load default configuration."""
        default_path = self.config_dir / "default.yaml"
        if default_path.exists():
            with open(default_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                return ScoringConfig(**data)
        return ScoringConfig()
