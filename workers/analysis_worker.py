from PySide6.QtCore import QThread, Signal

class AnalysisWorker(QThread):
    """Runs BurstGrouper pipeline in a background thread."""
    progress = Signal(int, str)       # (percentage 0-100, status message)
    group_ready = Signal(list)        # single group: list of (path, sharpness, is_best)
    finished = Signal(list)           # all groups: list of list of (path, sharpness, is_best)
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
            # Import here to keep imports clean
            from engine import BurstGrouper
            from core.model_manager import is_model_available, get_model_path
            from core.feature_extractor import FeatureExtractor

            # Setup feature extractor if model available
            extractor = None
            if is_model_available():
                extractor = FeatureExtractor(get_model_path())

            grouper = BurstGrouper(self.config, extractor, use_strategy_system=self.use_strategy_system)

            # Phase 1: Scan folder
            self.progress.emit(0, "扫描文件夹...")
            paths = grouper.scan_folder(self.folder_path)
            if not paths:
                self.progress.emit(100, "未找到图片文件")
                self.finished.emit([])
                return

            if self._is_cancelled: return

            # Phase 2: Extract metadata (0-60%)
            def meta_progress(idx, total, filename):
                if self._is_cancelled: return
                pct = int(idx / total * 60)
                self.progress.emit(pct, f"分析中 ({idx}/{total}): {filename}")

            meta = grouper.extract_all_metadata(paths, meta_progress)
            if self._is_cancelled: return

            # Phase 3: Group images (60-80%)
            def group_progress(idx, total):
                if self._is_cancelled: return
                pct = 60 + int(idx / total * 20)
                self.progress.emit(pct, f"分组中 ({idx}/{total})")

            groups = grouper.group_images(paths, meta, group_progress)
            if self._is_cancelled: return

            # Phase 4: Rank sharpness per group (80-100%)
            all_ranked = []
            for i, group in enumerate(groups):
                if self._is_cancelled: return
                ranked = grouper.rank_sharpness(group)
                all_ranked.append(ranked)
                self.group_ready.emit(ranked)
                pct = 80 + int((i + 1) / len(groups) * 20)
                self.progress.emit(pct, f"评估清晰度 ({i+1}/{len(groups)})")

            self.progress.emit(100, f"完成! 共 {len(all_ranked)} 组")
            self.finished.emit(all_ranked)

        except Exception as e:
            self.error.emit(str(e))
