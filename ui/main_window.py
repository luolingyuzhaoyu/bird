import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMainWindow, QMessageBox, QSplitter

from core.model_manager import (
    download_bird_detector_model,
    download_model,
    is_bird_detector_available,
    is_model_available,
)
from engine import ScoringConfig
from ui.center_panel import CenterPanel
from ui.image_preview import ImagePreviewOverlay
from ui.left_panel import LeftPanel
from ui.right_panel import RightPanel
from workers.analysis_worker import AnalysisWorker


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BirdBurst Studio")
        self.resize(1280, 800)
        self.setMinimumSize(900, 600)

        self._worker = None
        self._all_groups = []
        self._analysis_metadata: dict[str, dict] = {}
        self._preview_source_widget = None

        self._setup_ui()
        self._connect_signals()
        self._check_models()

    def _setup_ui(self):
        splitter = QSplitter(Qt.Horizontal)

        self.left_panel = LeftPanel()
        self.center_panel = CenterPanel()
        self.right_panel = RightPanel()

        splitter.addWidget(self.left_panel)
        splitter.addWidget(self.center_panel)
        splitter.addWidget(self.right_panel)
        splitter.setSizes([260, 660, 260])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)

        self.setCentralWidget(splitter)
        self._preview = ImagePreviewOverlay(self)
        self._preview.setVisible(False)

    def _connect_signals(self):
        self.left_panel.start_analysis.connect(self._on_start_analysis)
        self.left_panel.cancel_analysis.connect(self._on_cancel)

        self.center_panel.image_selected.connect(self.right_panel.show_image_info)
        self.center_panel.group_selected.connect(self.right_panel.set_group)
        self.center_panel.preview_requested.connect(self._on_preview_requested)
        self.center_panel.delete_unchecked.connect(self._on_delete_unchecked_group)

        self.right_panel.batch_cleanup_requested.connect(self._on_batch_cleanup)
        self._preview.check_toggled.connect(self._on_preview_check_toggled)

    def _check_models(self):
        status_lines: list[str] = []
        skip_prompts = os.environ.get("BIRDBURST_SKIP_MODEL_PROMPTS") == "1"

        if not is_bird_detector_available():
            reply = QMessageBox.No if skip_prompts else QMessageBox.question(
                self,
                "Download Bird Detector",
                "Bird ROI detection model not found.\nDownload now? (~11 MB)",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes,
            )
            if reply == QMessageBox.Yes:
                try:
                    self.left_panel.status_label.setText("Downloading bird detector model...")
                    download_bird_detector_model()
                    status_lines.append("Bird ROI detector ready.")
                except Exception as e:
                    QMessageBox.warning(
                        self,
                        "Detector Download Failed",
                        f"Bird ROI detection will stay disabled until the model is available.\n\n{e}",
                    )
                    status_lines.append("Bird ROI detector unavailable; full-image fallback will be used.")
            else:
                status_lines.append("Bird ROI detector skipped; full-image fallback will be used.")

        if not is_model_available():
            reply = QMessageBox.No if skip_prompts else QMessageBox.question(
                self,
                "Download Feature Model",
                "Feature extraction model not found.\nDownload now? (~8 MB)",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes,
            )
            if reply == QMessageBox.Yes:
                try:
                    self.left_panel.status_label.setText("Downloading feature model...")
                    download_model()
                    status_lines.append("Feature extractor ready.")
                except Exception as e:
                    QMessageBox.warning(
                        self,
                        "Feature Model Download Failed",
                        f"Deep feature scoring will stay disabled until the model is available.\n\n{e}",
                    )
                    status_lines.append("Feature extractor unavailable; classical scoring will be used.")
            else:
                status_lines.append("Feature extractor skipped; classical scoring will be used.")

        if status_lines:
            self.left_panel.status_label.setText("\n".join(status_lines))

    def _on_start_analysis(self, folder: str, threshold: float, time_interval: float, center_ratio: float):
        if self._worker and self._worker.isRunning():
            return

        config = ScoringConfig(
            similarity_threshold=threshold,
            time_interval_ms=time_interval,
            ssim_center_ratio=center_ratio,
        )

        use_ai = self.left_panel.is_ai_enabled()
        if use_ai:
            from core.plugin_loader import PluginLoader

            PluginLoader.load_all_plugins()

        self._all_groups = []
        self._analysis_metadata = {}
        self.right_panel.set_analysis_metadata({})
        self.right_panel.set_base_folder(folder)
        self.center_panel.clear_groups()
        self.center_panel.set_placeholder("Analyzing images...")
        self.left_panel.set_analyzing(True)
        self.right_panel.enable_batch_cleanup(False)

        self._worker = AnalysisWorker(folder, config, use_strategy_system=use_ai)
        self._worker.progress.connect(self.left_panel.update_progress)
        self._worker.group_ready.connect(self._on_group_ready)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_group_ready(self, group_data: list, group_metadata: dict):
        self._all_groups.append(group_data)
        self._analysis_metadata.update(group_metadata)
        self.right_panel.set_analysis_metadata(self._analysis_metadata)
        self.center_panel.add_group(group_data, group_metadata)

    def _on_finished(self, all_groups: list, metadata: dict):
        self.left_panel.set_analyzing(False)
        self._all_groups = all_groups
        self._analysis_metadata = dict(metadata)
        self.right_panel.set_analysis_metadata(self._analysis_metadata)
        if not all_groups:
            self.center_panel.set_placeholder("No similar bursts were found.")
            return

        total_images = sum(len(group) for group in all_groups)
        total_detected = sum(1 for item in metadata.values() if item.get("bird_bbox") is not None)
        self.left_panel.show_summary(total_images, len(all_groups))
        self.left_panel.status_label.setText(f"Bird ROI detections: {total_detected}/{len(metadata)} images.")
        self.right_panel.enable_batch_cleanup(True)

    def _on_error(self, message: str):
        self.left_panel.set_analyzing(False)
        self.left_panel.status_label.setText(f"Error: {message}")
        QMessageBox.critical(self, "Analysis Error", message)

    def _on_preview_requested(self, group_data: list, index: int):
        check_states = {}
        metadata = {}
        self._preview_source_widget = None
        for group_widget in self.center_panel._group_widgets:
            if group_widget.group_data is group_data:
                self._preview_source_widget = group_widget
                for thumb in group_widget._thumbnails:
                    check_states[thumb.image_path] = thumb.is_checked()
                metadata = group_widget.metadata_by_path
                break

        self._preview.setGeometry(self.rect())
        self._preview.show_preview(group_data, index, check_states, metadata)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._preview.isVisible():
            self._preview.setGeometry(self.rect())

    def _on_preview_check_toggled(self, path: str, checked: bool):
        if not self._preview_source_widget:
            return
        for thumb in self._preview_source_widget._thumbnails:
            if thumb.image_path == path:
                thumb.set_checked(checked)
                break
        self._preview_source_widget._update_status()

    def _on_cancel(self):
        if self._worker:
            self._worker.cancel()
            self.left_panel.set_analyzing(False)
            self.left_panel.status_label.setText("Analysis cancelled.")

    def _on_delete_unchecked_group(self, group_widget):
        unchecked = group_widget.get_unchecked_paths()
        if not unchecked:
            return

        reply = QMessageBox.question(
            self,
            "Confirm Move",
            f"Move {len(unchecked)} unchecked photos to _pending_delete?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        from utils.file_ops import move_to_pending_delete

        base = self.right_panel._base_folder
        success, failed = move_to_pending_delete(unchecked, base)
        group_widget.grey_out_paths(set(success))

        msg = f"Moved {len(success)} photos."
        if failed:
            msg += f" Failed: {len(failed)}."
        self.right_panel.result_label.setText(msg)

    def _on_batch_cleanup(self):
        non_selected = self.center_panel.get_all_non_selected_paths()
        if not non_selected:
            QMessageBox.information(self, "Batch Cleanup", "No unchecked photos to move.")
            return

        n_groups = self.center_panel.get_group_count()
        reply = QMessageBox.question(
            self,
            "Confirm Batch Cleanup",
            (
                f"Move {len(non_selected)} unchecked photos from {n_groups} groups "
                "to _pending_delete?\n\nEach group keeps the checked selections."
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        from utils.file_ops import move_to_pending_delete

        base = self.right_panel._base_folder
        success, failed = move_to_pending_delete(non_selected, base)
        self.center_panel.grey_out_paths(set(success))

        msg = f"Moved {len(success)} photos."
        if failed:
            msg += f" Failed: {len(failed)}."
        self.right_panel.result_label.setText(msg)
        self.right_panel.enable_batch_cleanup(False)

    def closeEvent(self, event):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(3000)
        super().closeEvent(event)
