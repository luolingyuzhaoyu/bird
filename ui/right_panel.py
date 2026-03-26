import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.exif_reader import extract_exif_display


class RightPanel(QWidget):
    """Right panel: EXIF details, bird ROI info, and actions."""

    batch_cleanup_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(240)
        self.setMaximumWidth(320)
        self._current_group = None
        self._base_folder = ""
        self._analysis_metadata: dict[str, dict] = {}

        from ui.metadata_panel import MetadataPanel

        self.metadata_panel = MetadataPanel()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        tab_widget = QTabWidget()

        details_widget = QWidget()
        details_layout = QVBoxLayout(details_widget)
        details_layout.setContentsMargins(12, 12, 12, 12)
        details_layout.setSpacing(10)

        title = QLabel("Photo Details")
        title.setStyleSheet("font-size: 16px; font-weight: bold; color: #89b4fa;")
        details_layout.addWidget(title)

        exif_frame = QFrame()
        exif_frame.setStyleSheet("background: #2d2d3d; border-radius: 6px; padding: 6px;")
        self._exif_grid = QGridLayout(exif_frame)
        self._exif_grid.setContentsMargins(8, 8, 8, 8)
        self._exif_grid.setSpacing(4)
        self._exif_grid.setColumnStretch(1, 1)
        self._exif_placeholder = QLabel("Click a photo to inspect EXIF.")
        self._exif_placeholder.setStyleSheet("color: #6c7086; font-size: 11px;")
        self._exif_grid.addWidget(self._exif_placeholder, 0, 0, 1, 2)
        details_layout.addWidget(exif_frame)

        self.filename_label = QLabel("")
        self.filename_label.setWordWrap(True)
        self.filename_label.setStyleSheet("color: #a6adc8; font-size: 11px;")
        details_layout.addWidget(self.filename_label)

        self.detection_label = QLabel("Bird ROI details will appear here.")
        self.detection_label.setWordWrap(True)
        self.detection_label.setStyleSheet(
            "background: #2d2d3d; border-radius: 6px; padding: 8px; color: #cdd6f4; font-size: 11px;"
        )
        details_layout.addWidget(self.detection_label)

        details_layout.addSpacing(10)

        group_title = QLabel("Group Actions")
        group_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #cdd6f4;")
        details_layout.addWidget(group_title)

        self.group_info_label = QLabel("No group selected")
        self.group_info_label.setStyleSheet("color: #a6adc8;")
        details_layout.addWidget(self.group_info_label)

        self.mark_btn = QPushButton("List Non-Best Files")
        self.mark_btn.setEnabled(False)
        self.mark_btn.clicked.connect(self._on_mark)
        details_layout.addWidget(self.mark_btn)

        self.move_btn = QPushButton("Move Non-Best to Pending")
        self.move_btn.setObjectName("dangerButton")
        self.move_btn.setEnabled(False)
        self.move_btn.clicked.connect(self._on_move)
        details_layout.addWidget(self.move_btn)

        details_layout.addSpacing(10)

        batch_title = QLabel("Batch Actions")
        batch_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #cdd6f4;")
        details_layout.addWidget(batch_title)

        self.batch_cleanup_btn = QPushButton("Batch Cleanup All Groups")
        self.batch_cleanup_btn.setObjectName("dangerButton")
        self.batch_cleanup_btn.setEnabled(False)
        self.batch_cleanup_btn.clicked.connect(self._on_batch_cleanup)
        details_layout.addWidget(self.batch_cleanup_btn)

        self.result_label = QLabel("")
        self.result_label.setWordWrap(True)
        self.result_label.setStyleSheet("color: #a6adc8; font-size: 11px;")
        details_layout.addWidget(self.result_label)

        details_layout.addStretch()

        tab_widget.addTab(details_widget, "Details")
        tab_widget.addTab(self.metadata_panel, "Metadata")
        layout.addWidget(tab_widget)

    def set_analysis_metadata(self, metadata: dict):
        self._analysis_metadata = dict(metadata)

    def _clear_exif_grid(self):
        while self._exif_grid.count():
            item = self._exif_grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def show_image_info(self, image_path: str):
        self.filename_label.setText(os.path.basename(image_path))
        self._clear_exif_grid()
        try:
            info = extract_exif_display(image_path)
            if not info:
                lbl = QLabel("No EXIF data")
                lbl.setStyleSheet("color: #6c7086; font-size: 11px;")
                self._exif_grid.addWidget(lbl, 0, 0, 1, 2)
            else:
                for row, (key, value) in enumerate(info.items()):
                    key_label = QLabel(key)
                    key_label.setObjectName("exifKey")
                    value_label = QLabel(str(value))
                    value_label.setObjectName("exifValue")
                    value_label.setWordWrap(True)
                    self._exif_grid.addWidget(key_label, row, 0, Qt.AlignTop)
                    self._exif_grid.addWidget(value_label, row, 1, Qt.AlignTop)
        except Exception as e:
            lbl = QLabel(f"Failed to read EXIF: {e}")
            lbl.setStyleSheet("color: #f38ba8; font-size: 11px;")
            lbl.setWordWrap(True)
            self._exif_grid.addWidget(lbl, 0, 0, 1, 2)

        meta = self._analysis_metadata.get(image_path, {})
        bbox = meta.get("bird_bbox")
        confidence = meta.get("bird_confidence")
        roi_sharpness = meta.get("roi_sharpness")
        if bbox is None:
            self.detection_label.setText(
                "Bird ROI: not detected in this frame.\nGrouping and ranking fall back to the full image."
            )
            return

        x1, y1, x2, y2 = bbox
        sharpness_text = f"{roi_sharpness:.1f}" if roi_sharpness is not None else "n/a"
        conf_text = f"{confidence:.2f}" if confidence is not None else "n/a"
        self.detection_label.setText(
            f"Bird ROI detected\n"
            f"Confidence: {conf_text}\n"
            f"BBox: ({x1}, {y1}) -> ({x2}, {y2})\n"
            f"ROI sharpness: {sharpness_text}"
        )

    def set_base_folder(self, folder: str):
        self._base_folder = folder

    def set_group(self, group_data: list):
        self._current_group = group_data
        if group_data:
            n_total = len(group_data)
            n_non_best = sum(1 for _, _, is_best in group_data if not is_best)
            self.group_info_label.setText(f"{n_total} photos, {n_non_best} non-best")
            self.mark_btn.setEnabled(True)
            self.move_btn.setEnabled(n_non_best > 0)
            self.result_label.setText("")
            best = next((path for path, _, is_best in group_data if is_best), group_data[0][0])
            self.show_image_info(best)
        else:
            self.group_info_label.setText("No group selected")
            self.mark_btn.setEnabled(False)
            self.move_btn.setEnabled(False)

    def enable_batch_cleanup(self, enabled: bool):
        self.batch_cleanup_btn.setEnabled(enabled)

    def _on_mark(self):
        if not self._current_group:
            return
        non_best = [path for path, _, is_best in self._current_group if not is_best]
        names = [os.path.basename(path) for path in non_best]
        self.result_label.setText(f"Non-best files ({len(names)}):\n" + "\n".join(names))

    def _on_move(self):
        if not self._current_group:
            return
        non_best = [path for path, _, is_best in self._current_group if not is_best]
        if not non_best:
            return

        reply = QMessageBox.question(
            self,
            "Confirm Move",
            f"Move {len(non_best)} non-best photos to _pending_delete?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        from utils.file_ops import move_to_pending_delete

        success, failed = move_to_pending_delete(non_best, self._base_folder)
        msg = f"Moved {len(success)} photos."
        if failed:
            msg += f" Failed: {len(failed)}."
        self.result_label.setText(msg)

    def _on_batch_cleanup(self):
        self.batch_cleanup_requested.emit()
