from PySide6.QtCore import QThread, Signal


class AnalysisWorker(QThread):
    """Runs the grouping pipeline in a background thread."""

    progress = Signal(int, str)       # (percentage 0-100, status message)
    group_ready = Signal(list, dict)  # single group + metadata for that group
    finished = Signal(list, dict)     # all groups + metadata map
    error = Signal(str)               # error message

    def __init__(self, folder_path: str, config, use_strategy_system: bool = False, parent=None):
        super().__init__(parent)
        self.folder_path = folder_path
        self.config = config
        self.use_strategy_system = use_strategy_system
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        try:
            from core.bird_detector import BirdDetector
            from core.feature_extractor import FeatureExtractor
            from core.model_manager import (
                get_bird_detector_model_path,
                get_model_path,
                is_bird_detector_available,
                is_model_available,
            )
            from engine import BurstGrouper

            extractor = None
            if is_model_available():
                try:
                    extractor = FeatureExtractor(get_model_path())
                except Exception:
                    extractor = None

            bird_detector = None
            if is_bird_detector_available():
                try:
                    bird_detector = BirdDetector(
                        get_bird_detector_model_path(),
                        confidence_threshold=self.config.bird_confidence_threshold,
                    )
                except Exception:
                    bird_detector = None

            grouper = BurstGrouper(
                self.config,
                extractor,
                bird_detector=bird_detector,
                use_strategy_system=self.use_strategy_system,
            )

            self.progress.emit(0, "Scanning folder...")
            paths = grouper.scan_folder(self.folder_path)
            if not paths:
                self.progress.emit(100, "No supported images found.")
                self.finished.emit([], {})
                return

            if self._is_cancelled:
                return

            def meta_progress(idx, total, filename):
                if self._is_cancelled:
                    return
                pct = int(idx / total * 60)
                self.progress.emit(pct, f"Analyzing ({idx}/{total}): {filename}")

            meta = grouper.extract_all_metadata(paths, meta_progress)
            if self._is_cancelled:
                return

            def group_progress(idx, total):
                if self._is_cancelled:
                    return
                pct = 60 + int(idx / total * 20)
                self.progress.emit(pct, f"Grouping ({idx}/{total})")

            groups = grouper.group_images(paths, meta, group_progress)
            if self._is_cancelled:
                return

            all_ranked = []
            total_groups = max(len(groups), 1)
            for i, group in enumerate(groups):
                if self._is_cancelled:
                    return
                ranked = grouper.rank_sharpness(group, meta)
                all_ranked.append(ranked)
                group_meta = {path: meta[path] for path in group}
                self.group_ready.emit(ranked, group_meta)
                pct = 80 + int((i + 1) / total_groups * 20)
                self.progress.emit(pct, f"Ranking sharpness ({i + 1}/{total_groups})")

            self.progress.emit(100, f"Done! {len(all_ranked)} groups ready.")
            self.finished.emit(all_ranked, meta)
        except Exception as e:
            self.error.emit(str(e))
