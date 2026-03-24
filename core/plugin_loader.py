"""Plugin loader for AI enhancements."""

import importlib
import os
from pathlib import Path
from core.scoring_strategy import StrategyRegistry


class PluginLoader:
    """Load and register AI enhancement plugins."""

    @staticmethod
    def load_all_plugins():
        """Load all available AI plugins."""
        plugins_loaded = []

        try:
            from plugins.ai_enhancements.aesthetic_scorer import AestheticStrategy
            StrategyRegistry.register("aesthetic", AestheticStrategy(), 0.15)
            plugins_loaded.append("aesthetic")
        except Exception:
            pass

        try:
            from plugins.ai_enhancements.blur_detector import BlurDetectionStrategy
            StrategyRegistry.register("blur", BlurDetectionStrategy(), 0.1)
            plugins_loaded.append("blur")
        except Exception:
            pass

        try:
            from plugins.ai_enhancements.subject_detector import SubjectDetectionStrategy
            StrategyRegistry.register("subject", SubjectDetectionStrategy(), 0.15)
            plugins_loaded.append("subject")
        except Exception:
            pass

        return plugins_loaded

    @staticmethod
    def unload_all_plugins():
        """Unload all AI plugins."""
        StrategyRegistry.unregister("aesthetic")
        StrategyRegistry.unregister("blur")
        StrategyRegistry.unregister("subject")
