import math
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel, QSlider,
    QFileDialog, QProgressBar, QSpacerItem, QSizePolicy, QComboBox, QCheckBox
)
from PySide6.QtCore import Signal, Qt


class LeftPanel(QWidget):
    """Left panel: folder picker, parameter sliders, start button."""
    start_analysis = Signal(str, float, float, float)  # folder, threshold, time_interval, center_ratio
    cancel_analysis = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(260)
        self.setMaximumWidth(320)
        self._folder_path = ""

        # Initialize config manager
        from core.config_manager import ConfigManager
        self.config_manager = ConfigManager()

        self._setup_ui()

    # ── Logarithmic time slider helpers ──
    @staticmethod
    def _slider_to_ms(v: int) -> float:
        """Map slider 0-1000 → 10ms..30000ms via log scale: 10 * 3000^(v/1000)."""
        return 10.0 * (3000.0 ** (v / 1000.0))

    @staticmethod
    def _ms_to_slider(ms: float) -> int:
        """Inverse of _slider_to_ms."""
        if ms <= 10:
            return 0
        return int(round(1000.0 * math.log(ms / 10.0) / math.log(3000.0)))

    @staticmethod
    def _format_time(ms: float) -> str:
        if ms < 1000:
            return f"{int(round(ms))} ms"
        return f"{ms / 1000:.1f} s"

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Title
        title = QLabel("BirdBurst Studio")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #89b4fa;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("智能连拍筛选工具")
        subtitle.setStyleSheet("font-size: 11px; color: #a6adc8;")
        subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle)

        # Folder picker
        self.folder_btn = QPushButton("📁 选择文件夹")
        self.folder_btn.clicked.connect(self._pick_folder)
        layout.addWidget(self.folder_btn)

        self.folder_label = QLabel("未选择文件夹")
        self.folder_label.setWordWrap(True)
        self.folder_label.setStyleSheet("color: #a6adc8; font-size: 11px;")
        layout.addWidget(self.folder_label)

        # Separator
        layout.addSpacing(10)

        # Preset selector
        preset_title = QLabel("配置预设:")
        layout.addWidget(preset_title)
        self.preset_combo = QComboBox()
        self.preset_combo.addItem("默认配置", "default")
        presets = self.config_manager.list_presets()
        for preset in presets:
            self.preset_combo.addItem(preset["name"], preset["key"])
        self.preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        layout.addWidget(self.preset_combo)

        # AI enhancement checkbox
        self.ai_checkbox = QCheckBox("启用AI增强")
        self.ai_checkbox.setStyleSheet("color: #a6adc8;")
        layout.addWidget(self.ai_checkbox)

        # Separator
        layout.addSpacing(10)

        # Similarity threshold slider (0.50 - 1.00)
        thresh_title = QLabel("相似度阈值:")
        layout.addWidget(thresh_title)
        thresh_hint = QLabel("值越高，分组越严格")
        thresh_hint.setStyleSheet("color: #6c7086; font-size: 10px;")
        layout.addWidget(thresh_hint)
        self.threshold_slider = QSlider(Qt.Horizontal)
        self.threshold_slider.setRange(50, 100)
        self.threshold_slider.setValue(65)
        self.threshold_slider.setTickInterval(5)
        self.threshold_label = QLabel("0.65")
        self.threshold_slider.valueChanged.connect(
            lambda v: self.threshold_label.setText(f"{v / 100:.2f}")
        )
        layout.addWidget(self.threshold_slider)
        layout.addWidget(self.threshold_label)

        # Time interval slider — logarithmic 10ms ~ 30000ms
        time_title = QLabel("时间间隔:")
        layout.addWidget(time_title)
        time_hint = QLabel("同一连拍的最大时间间隔")
        time_hint.setStyleSheet("color: #6c7086; font-size: 10px;")
        layout.addWidget(time_hint)
        self.time_slider = QSlider(Qt.Horizontal)
        self.time_slider.setRange(0, 1000)
        self.time_slider.setValue(self._ms_to_slider(500))
        self.time_slider.setSingleStep(10)
        self.time_label = QLabel(self._format_time(500))
        self.time_slider.valueChanged.connect(self._on_time_slider_changed)
        layout.addWidget(self.time_slider)
        layout.addWidget(self.time_label)

        # Center weight slider (0.0 - 1.0)
        center_title = QLabel("中心权重:")
        layout.addWidget(center_title)
        center_hint = QLabel("清晰度评估时中心区域的权重")
        center_hint.setStyleSheet("color: #6c7086; font-size: 10px;")
        layout.addWidget(center_hint)
        self.center_slider = QSlider(Qt.Horizontal)
        self.center_slider.setRange(0, 100)
        self.center_slider.setValue(60)
        self.center_label = QLabel("0.60")
        self.center_slider.valueChanged.connect(
            lambda v: self.center_label.setText(f"{v / 100:.2f}")
        )
        layout.addWidget(self.center_slider)
        layout.addWidget(self.center_label)

        layout.addSpacing(10)

        # Start / Cancel buttons
        self.start_btn = QPushButton("🚀 开始分析")
        self.start_btn.setObjectName("successButton")
        self.start_btn.clicked.connect(self._on_start)
        self.start_btn.setEnabled(False)
        layout.addWidget(self.start_btn)

        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.cancel_analysis.emit)
        self.cancel_btn.setVisible(False)
        layout.addWidget(self.cancel_btn)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setTextVisible(True)
        layout.addWidget(self.progress_bar)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #a6adc8; font-size: 11px;")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        # Summary (shown after analysis)
        self.summary_label = QLabel("")
        self.summary_label.setWordWrap(True)
        self.summary_label.setStyleSheet("color: #a6e3a1; font-size: 11px;")
        self.summary_label.setVisible(False)
        layout.addWidget(self.summary_label)

        layout.addStretch()

    def _on_time_slider_changed(self, v: int):
        ms = self._slider_to_ms(v)
        self.time_label.setText(self._format_time(ms))

    def _on_preset_changed(self, index: int):
        """Load preset and update sliders."""
        preset_key = self.preset_combo.currentData()
        try:
            if preset_key == "default":
                config = self.config_manager.load_default()
            else:
                config = self.config_manager.load_preset(preset_key)

            # Update sliders
            self.threshold_slider.setValue(int(config.similarity_threshold * 100))
            self.time_slider.setValue(self._ms_to_slider(config.time_interval_ms))
            self.center_slider.setValue(int(config.ssim_center_ratio * 100))
        except Exception:
            pass

    def _pick_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "选择照片文件夹")
        if folder:
            self._folder_path = folder
            # Show abbreviated path
            display = folder if len(folder) < 35 else "..." + folder[-32:]
            self.folder_label.setText(display)
            self.start_btn.setEnabled(True)

    def _on_start(self):
        if not self._folder_path:
            return
        threshold = self.threshold_slider.value() / 100.0
        time_interval = self._slider_to_ms(self.time_slider.value())
        center_ratio = self.center_slider.value() / 100.0
        self.summary_label.setVisible(False)
        self.start_analysis.emit(self._folder_path, threshold, time_interval, center_ratio)

    def set_analyzing(self, analyzing: bool):
        """Toggle UI state between analyzing and idle."""
        self.start_btn.setVisible(not analyzing)
        self.cancel_btn.setVisible(analyzing)
        self.progress_bar.setVisible(analyzing)
        self.folder_btn.setEnabled(not analyzing)
        self.threshold_slider.setEnabled(not analyzing)
        self.time_slider.setEnabled(not analyzing)
        self.center_slider.setEnabled(not analyzing)
        if not analyzing:
            self.progress_bar.setValue(0)

    def show_summary(self, total_images: int, total_groups: int):
        """Show analysis summary after completion."""
        self.summary_label.setText(
            f"✅ 分析完成: {total_images} 张照片, {total_groups} 个分组"
        )
        self.summary_label.setVisible(True)

    def update_progress(self, percent: int, message: str):
        self.progress_bar.setValue(percent)
        self.status_label.setText(message)

    def is_ai_enabled(self) -> bool:
        """Check if AI enhancement is enabled."""
        return self.ai_checkbox.isChecked()
