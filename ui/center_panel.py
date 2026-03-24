from PySide6.QtWidgets import QScrollArea, QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Signal, Qt, QTimer
from ui.group_widget import GroupWidget
from utils.image_cache import ImageCache


class CenterPanel(QScrollArea):
    """Scrollable center panel displaying burst groups with lazy loading."""
    image_selected = Signal(str)       # path of clicked image
    group_selected = Signal(list)      # group_data of selected group
    preview_requested = Signal(list, int)  # (group_data, index) for overlay
    delete_unchecked = Signal(object)  # per-group delete request

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setMinimumWidth(400)

        self._cache = ImageCache()
        self._group_widgets: list[GroupWidget] = []

        # Container widget
        self._container = QWidget()
        self._layout = QVBoxLayout(self._container)
        self._layout.setContentsMargins(8, 8, 8, 8)
        self._layout.setSpacing(12)
        self._layout.setAlignment(Qt.AlignTop)

        # Placeholder
        self._placeholder = QLabel("选择文件夹并开始分析以查看分组结果")
        self._placeholder.setAlignment(Qt.AlignCenter)
        self._placeholder.setStyleSheet("color: #a6adc8; font-size: 14px; padding: 40px;")
        self._layout.addWidget(self._placeholder)

        self.setWidget(self._container)

        # Lazy loading timer - triggers visibility check on scroll
        self.verticalScrollBar().valueChanged.connect(self._on_scroll)
        self._lazy_timer = QTimer()
        self._lazy_timer.setSingleShot(True)
        self._lazy_timer.setInterval(100)
        self._lazy_timer.timeout.connect(self._update_visible)

    def clear_groups(self):
        """Remove all group widgets."""
        for w in self._group_widgets:
            self._layout.removeWidget(w)
            w.deleteLater()
        self._group_widgets.clear()
        self._cache.clear()
        self._placeholder.setVisible(True)

    def set_placeholder(self, text: str):
        self._placeholder.setText(text)
        self._placeholder.setVisible(True)

    def add_group(self, group_data: list):
        """Add a single group card. group_data: list of (path, sharpness, is_best)."""
        self._placeholder.setVisible(False)
        widget = GroupWidget(group_data, self._cache)
        widget.image_selected.connect(self.image_selected.emit)
        widget.group_selected.connect(lambda w: self.group_selected.emit(w.group_data))
        widget.preview_requested.connect(self.preview_requested.emit)
        widget.delete_unchecked.connect(self.delete_unchecked.emit)
        self._layout.addWidget(widget)
        self._group_widgets.append(widget)
        # Trigger lazy load check
        self._lazy_timer.start()

    def set_all_groups(self, all_groups: list):
        """Replace all groups at once."""
        self.clear_groups()
        if not all_groups:
            self.set_placeholder("未找到可分组的照片")
            return
        for group_data in all_groups:
            self.add_group(group_data)

    def get_all_non_selected_paths(self) -> list[str]:
        """Collect non-selected paths from all groups."""
        paths = []
        for w in self._group_widgets:
            paths.extend(w.get_non_selected_paths())
        return paths

    def get_group_count(self) -> int:
        return len(self._group_widgets)

    def get_total_image_count(self) -> int:
        return sum(len(w.group_data) for w in self._group_widgets)

    def grey_out_paths(self, paths: set[str]):
        """Grey out moved thumbnails across all groups."""
        for w in self._group_widgets:
            w.grey_out_paths(paths)

    def _on_scroll(self):
        self._lazy_timer.start()

    def _update_visible(self):
        """Load/unload group images based on viewport visibility."""
        viewport_rect = self.viewport().rect()
        viewport_top = self.verticalScrollBar().value()
        viewport_bottom = viewport_top + viewport_rect.height()
        margin = 300  # preload margin in pixels

        for widget in self._group_widgets:
            widget_top = widget.y()
            widget_bottom = widget_top + widget.height()
            if widget_bottom >= (viewport_top - margin) and widget_top <= (viewport_bottom + margin):
                widget.load_visible()
            else:
                widget.unload()
