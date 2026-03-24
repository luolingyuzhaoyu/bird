from PySide6.QtWidgets import QMainWindow, QSplitter, QMessageBox
from PySide6.QtCore import Qt
from ui.left_panel import LeftPanel
from ui.center_panel import CenterPanel
from ui.right_panel import RightPanel
from ui.image_preview import ImagePreviewOverlay
from workers.analysis_worker import AnalysisWorker
from engine import ScoringConfig
from core.model_manager import is_model_available, download_model


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BirdBurst Studio")
        self.resize(1280, 800)
        self.setMinimumSize(900, 600)

        self._worker = None
        self._all_groups = []
        self._setup_ui()
        self._connect_signals()
        self._check_model()

    def _setup_ui(self):
        splitter = QSplitter(Qt.Horizontal)

        self.left_panel = LeftPanel()
        self.center_panel = CenterPanel()
        self.right_panel = RightPanel()

        splitter.addWidget(self.left_panel)
        splitter.addWidget(self.center_panel)
        splitter.addWidget(self.right_panel)

        # Set initial proportions (left:center:right = 1:2:1)
        splitter.setSizes([260, 660, 260])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)

        self.setCentralWidget(splitter)

        # Preview overlay — parented to this window, hidden by default
        self._preview = ImagePreviewOverlay(self)
        self._preview.setVisible(False)

    def _connect_signals(self):
        # Left panel -> start analysis
        self.left_panel.start_analysis.connect(self._on_start_analysis)
        self.left_panel.cancel_analysis.connect(self._on_cancel)

        # Center panel -> right panel
        self.center_panel.image_selected.connect(self.right_panel.show_image_info)
        self.center_panel.group_selected.connect(self.right_panel.set_group)

        # Center panel -> preview overlay
        self.center_panel.preview_requested.connect(self._on_preview_requested)

        # Center panel -> per-group delete
        self.center_panel.delete_unchecked.connect(self._on_delete_unchecked_group)

        # Right panel -> batch cleanup
        self.right_panel.batch_cleanup_requested.connect(self._on_batch_cleanup)

        # Preview overlay -> sync check state back to thumbnails
        self._preview.check_toggled.connect(self._on_preview_check_toggled)
        self._preview_source_widget = None

    def _on_preview_requested(self, group_data: list, index: int):
        """Open the image preview overlay with current check states."""
        # Find the group widget that owns this group_data to read check states
        check_states = {}
        self._preview_source_widget = None
        for gw in self.center_panel._group_widgets:
            if gw.group_data is group_data:
                self._preview_source_widget = gw
                for thumb in gw._thumbnails:
                    check_states[thumb.image_path] = thumb.is_checked()
                break
        self._preview.setGeometry(self.rect())
        self._preview.show_preview(group_data, index, check_states)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._preview.isVisible():
            self._preview.setGeometry(self.rect())

    def _on_preview_check_toggled(self, path: str, checked: bool):
        """Sync check state from preview overlay back to the source group's thumbnail."""
        gw = self._preview_source_widget
        if not gw:
            return
        for thumb in gw._thumbnails:
            if thumb.image_path == path:
                thumb.set_checked(checked)
                break
        gw._update_status()

    def _check_model(self):
        if not is_model_available():
            reply = QMessageBox.question(
                self,
                "下载模型",
                "MobileNetV3 模型未找到。\n是否下载? (约 8MB)\n\n如果跳过，将不使用深度特征进行分组。",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes
            )
            if reply == QMessageBox.Yes:
                try:
                    self.left_panel.status_label.setText("正在下载模型...")
                    download_model()
                    self.left_panel.status_label.setText("模型下载完成!")
                except Exception as e:
                    QMessageBox.warning(self, "下载失败", f"模型下载失败: {e}\n将不使用深度特征。")
                    self.left_panel.status_label.setText("模型不可用")

    def _on_start_analysis(self, folder: str, threshold: float, time_interval: float, center_ratio: float):
        if self._worker and self._worker.isRunning():
            return

        config = ScoringConfig(
            similarity_threshold=threshold,
            time_interval_ms=time_interval,
            ssim_center_ratio=center_ratio,
        )

        # Check if AI is enabled
        use_ai = self.left_panel.is_ai_enabled()
        if use_ai:
            from core.plugin_loader import PluginLoader
            PluginLoader.load_all_plugins()

        self._all_groups = []
        self.right_panel.set_base_folder(folder)
        self.center_panel.clear_groups()
        self.center_panel.set_placeholder("正在分析中...")
        self.left_panel.set_analyzing(True)
        self.right_panel.enable_batch_cleanup(False)

        self._worker = AnalysisWorker(folder, config, use_strategy_system=use_ai)
        self._worker.progress.connect(self.left_panel.update_progress)
        self._worker.group_ready.connect(self._on_group_ready)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_group_ready(self, group_data: list):
        self._all_groups.append(group_data)
        self.center_panel.add_group(group_data)

    def _on_cancel(self):
        if self._worker:
            self._worker.cancel()
            self.left_panel.set_analyzing(False)
            self.left_panel.status_label.setText("已取消")

    def _on_finished(self, all_groups):
        self.left_panel.set_analyzing(False)
        self._all_groups = all_groups
        if not all_groups:
            self.center_panel.set_placeholder("未找到可分组的照片")
        else:
            total_images = sum(len(g) for g in all_groups)
            self.left_panel.show_summary(total_images, len(all_groups))
            self.right_panel.enable_batch_cleanup(True)

    def _on_error(self, message):
        self.left_panel.set_analyzing(False)
        self.left_panel.status_label.setText(f"错误: {message}")
        QMessageBox.critical(self, "分析错误", message)

    def _on_delete_unchecked_group(self, group_widget):
        """Delete unchecked images from a single group."""
        unchecked = group_widget.get_unchecked_paths()
        if not unchecked:
            return

        reply = QMessageBox.question(
            self, "确认删除",
            f"将该组 {len(unchecked)} 张未选中照片移动到 _pending_delete 文件夹?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        from utils.file_ops import move_to_pending_delete
        base = self.right_panel._base_folder
        success, failed = move_to_pending_delete(unchecked, base)
        group_widget.grey_out_paths(set(success))

        msg = f"成功移动 {len(success)} 张"
        if failed:
            msg += f"，失败 {len(failed)} 张"
        self.right_panel.result_label.setText(msg)

    def _on_batch_cleanup(self):
        """Batch cleanup: move all non-selected images across all groups."""
        non_selected = self.center_panel.get_all_non_selected_paths()
        if not non_selected:
            QMessageBox.information(self, "批量清理", "没有需要清理的照片。")
            return

        n_groups = self.center_panel.get_group_count()
        reply = QMessageBox.question(
            self, "确认批量清理",
            f"将从 {n_groups} 个分组中移动 {len(non_selected)} 张未选中照片到 _pending_delete 文件夹?\n\n"
            f"每组保留 1 张选中的照片。",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        from utils.file_ops import move_to_pending_delete
        base = self.right_panel._base_folder
        success, failed = move_to_pending_delete(non_selected, base)

        # Grey out moved thumbnails
        self.center_panel.grey_out_paths(set(success))

        msg = f"成功移动 {len(success)} 张照片"
        if failed:
            msg += f"，失败 {len(failed)} 张"
        self.right_panel.result_label.setText(msg)
        self.right_panel.enable_batch_cleanup(False)

    def closeEvent(self, event):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(3000)
        super().closeEvent(event)
