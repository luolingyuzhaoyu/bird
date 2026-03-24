import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QMessageBox,
    QGridLayout, QFrame, QTabWidget
)
from PySide6.QtCore import Qt, Signal
from core.exif_reader import extract_exif_display


class RightPanel(QWidget):
    """Right panel: EXIF details and action buttons."""
    batch_cleanup_requested = Signal()  # request batch cleanup from main window

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(240)
        self.setMaximumWidth(320)
        self._current_group = None
        self._base_folder = ""

        # Import metadata panel
        from ui.metadata_panel import MetadataPanel
        self.metadata_panel = MetadataPanel()

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Create tab widget
        tab_widget = QTabWidget()

        # Details tab (original content)
        details_widget = QWidget()
        details_layout = QVBoxLayout(details_widget)
        details_layout.setContentsMargins(12, 12, 12, 12)
        details_layout.setSpacing(10)

        # Title
        title = QLabel("照片详情")
        title.setStyleSheet("font-size: 16px; font-weight: bold; color: #89b4fa;")
        details_layout.addWidget(title)

        # EXIF info display — grid layout
        exif_frame = QFrame()
        exif_frame.setStyleSheet("background: #2d2d3d; border-radius: 6px; padding: 6px;")
        self._exif_grid = QGridLayout(exif_frame)
        self._exif_grid.setContentsMargins(8, 8, 8, 8)
        self._exif_grid.setSpacing(4)
        self._exif_grid.setColumnStretch(1, 1)

        self._exif_placeholder = QLabel("点击照片查看 EXIF 信息")
        self._exif_placeholder.setStyleSheet("color: #6c7086; font-size: 11px;")
        self._exif_grid.addWidget(self._exif_placeholder, 0, 0, 1, 2)

        details_layout.addWidget(exif_frame)

        # Selected image filename
        self.filename_label = QLabel("")
        self.filename_label.setWordWrap(True)
        self.filename_label.setStyleSheet("color: #a6adc8; font-size: 11px;")
        details_layout.addWidget(self.filename_label)

        details_layout.addSpacing(10)

        # Group actions section
        group_title = QLabel("分组操作")
        group_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #cdd6f4;")
        details_layout.addWidget(group_title)

        self.group_info_label = QLabel("未选择分组")
        self.group_info_label.setStyleSheet("color: #a6adc8;")
        details_layout.addWidget(self.group_info_label)

        self.mark_btn = QPushButton("🏷️ 一键标记非最佳照片")
        self.mark_btn.setEnabled(False)
        self.mark_btn.clicked.connect(self._on_mark)
        details_layout.addWidget(self.mark_btn)

        self.move_btn = QPushButton("🗑️ 移动到待删文件夹")
        self.move_btn.setObjectName("dangerButton")
        self.move_btn.setEnabled(False)
        self.move_btn.clicked.connect(self._on_move)
        details_layout.addWidget(self.move_btn)

        details_layout.addSpacing(10)

        # Batch cleanup — all groups
        batch_title = QLabel("批量操作")
        batch_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #cdd6f4;")
        details_layout.addWidget(batch_title)

        self.batch_cleanup_btn = QPushButton("🧹 批量清理所有分组")
        self.batch_cleanup_btn.setObjectName("dangerButton")
        self.batch_cleanup_btn.setEnabled(False)
        self.batch_cleanup_btn.clicked.connect(self._on_batch_cleanup)
        details_layout.addWidget(self.batch_cleanup_btn)

        self.result_label = QLabel("")
        self.result_label.setWordWrap(True)
        self.result_label.setStyleSheet("color: #a6adc8; font-size: 11px;")
        details_layout.addWidget(self.result_label)

        details_layout.addStretch()

        # Add tabs
        tab_widget.addTab(details_widget, "详情")
        tab_widget.addTab(self.metadata_panel, "元数据")

        layout.addWidget(tab_widget)

    def _clear_exif_grid(self):
        """Remove all items from the EXIF grid."""
        while self._exif_grid.count():
            item = self._exif_grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

    def show_image_info(self, image_path: str):
        """Display EXIF info for the given image."""
        self.filename_label.setText(os.path.basename(image_path))
        self._clear_exif_grid()
        try:
            info = extract_exif_display(image_path)
            if not info:
                lbl = QLabel("无 EXIF 数据")
                lbl.setStyleSheet("color: #6c7086; font-size: 11px;")
                self._exif_grid.addWidget(lbl, 0, 0, 1, 2)
                return
            for row, (k, v) in enumerate(info.items()):
                key_label = QLabel(k)
                key_label.setObjectName("exifKey")
                val_label = QLabel(str(v))
                val_label.setObjectName("exifValue")
                val_label.setWordWrap(True)
                self._exif_grid.addWidget(key_label, row, 0, Qt.AlignTop)
                self._exif_grid.addWidget(val_label, row, 1, Qt.AlignTop)
        except Exception as e:
            lbl = QLabel(f"读取 EXIF 失败: {e}")
            lbl.setStyleSheet("color: #f38ba8; font-size: 11px;")
            lbl.setWordWrap(True)
            self._exif_grid.addWidget(lbl, 0, 0, 1, 2)

    def set_base_folder(self, folder: str):
        self._base_folder = folder

    def set_group(self, group_data: list):
        """Set the current group for actions."""
        self._current_group = group_data
        if group_data:
            n_total = len(group_data)
            n_non_best = sum(1 for _, _, b in group_data if not b)
            self.group_info_label.setText(f"共 {n_total} 张, 非最佳 {n_non_best} 张")
            self.mark_btn.setEnabled(True)
            self.move_btn.setEnabled(n_non_best > 0)
            self.result_label.setText("")
            best = next((p for p, s, b in group_data if b), group_data[0][0])
            self.show_image_info(best)
        else:
            self.group_info_label.setText("未选择分组")
            self.mark_btn.setEnabled(False)
            self.move_btn.setEnabled(False)

    def enable_batch_cleanup(self, enabled: bool):
        self.batch_cleanup_btn.setEnabled(enabled)

    def _on_mark(self):
        if not self._current_group:
            return
        non_best = [p for p, s, b in self._current_group if not b]
        names = [os.path.basename(p) for p in non_best]
        self.result_label.setText(f"已标记 {len(names)} 张非最佳:\n" + "\n".join(names))

    def _on_move(self):
        if not self._current_group:
            return
        non_best = [p for p, s, b in self._current_group if not b]
        if not non_best:
            return

        reply = QMessageBox.question(
            self, "确认移动",
            f"将 {len(non_best)} 张非最佳照片移动到 _pending_delete 文件夹?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        from utils.file_ops import move_to_pending_delete
        success, failed = move_to_pending_delete(non_best, self._base_folder)
        msg = f"成功移动 {len(success)} 张"
        if failed:
            msg += f", 失败 {len(failed)} 张"
        self.result_label.setText(msg)

    def _on_batch_cleanup(self):
        self.batch_cleanup_requested.emit()
