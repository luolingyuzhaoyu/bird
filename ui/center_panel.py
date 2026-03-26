from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtWidgets import QLabel, QScrollArea, QVBoxLayout, QWidget

from ui.group_widget import GroupWidget
from utils.image_cache import ImageCache


class CenterPanel(QScrollArea):
    """Scrollable center panel displaying burst groups with lazy loading."""

    image_selected = Signal(str)
    group_selected = Signal(list)
    preview_requested = Signal(list, int)
    delete_unchecked = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setMinimumWidth(400)

        self._cache = ImageCache()
        self._group_widgets: list[GroupWidget] = []

        self._container = QWidget()
        self._layout = QVBoxLayout(self._container)
        self._layout.setContentsMargins(8, 8, 8, 8)
        self._layout.setSpacing(12)
        self._layout.setAlignment(Qt.AlignTop)

        self._placeholder = QLabel("Choose a folder and start analysis to see grouped bursts.")
        self._placeholder.setAlignment(Qt.AlignCenter)
        self._placeholder.setStyleSheet("color: #a6adc8; font-size: 14px; padding: 40px;")
        self._layout.addWidget(self._placeholder)

        self.setWidget(self._container)

        self.verticalScrollBar().valueChanged.connect(self._on_scroll)
        self._lazy_timer = QTimer()
        self._lazy_timer.setSingleShot(True)
        self._lazy_timer.setInterval(100)
        self._lazy_timer.timeout.connect(self._update_visible)

    def clear_groups(self):
        for widget in self._group_widgets:
            self._layout.removeWidget(widget)
            widget.deleteLater()
        self._group_widgets.clear()
        self._cache.clear()
        self._placeholder.setVisible(True)

    def set_placeholder(self, text: str):
        self._placeholder.setText(text)
        self._placeholder.setVisible(True)

    def add_group(self, group_data: list, metadata_by_path: dict | None = None):
        self._placeholder.setVisible(False)
        widget = GroupWidget(group_data, self._cache, metadata_by_path=metadata_by_path or {})
        widget.image_selected.connect(self.image_selected.emit)
        widget.group_selected.connect(lambda w: self.group_selected.emit(w.group_data))
        widget.preview_requested.connect(self.preview_requested.emit)
        widget.delete_unchecked.connect(self.delete_unchecked.emit)
        self._layout.addWidget(widget)
        self._group_widgets.append(widget)
        self._lazy_timer.start()

    def set_all_groups(self, all_groups: list):
        self.clear_groups()
        if not all_groups:
            self.set_placeholder("No similar bursts were found.")
            return
        for group_data in all_groups:
            self.add_group(group_data)

    def get_all_non_selected_paths(self) -> list[str]:
        paths = []
        for widget in self._group_widgets:
            paths.extend(widget.get_non_selected_paths())
        return paths

    def get_group_count(self) -> int:
        return len(self._group_widgets)

    def get_total_image_count(self) -> int:
        return sum(len(widget.group_data) for widget in self._group_widgets)

    def grey_out_paths(self, paths: set[str]):
        for widget in self._group_widgets:
            widget.grey_out_paths(paths)

    def _on_scroll(self):
        self._lazy_timer.start()

    def _update_visible(self):
        viewport_rect = self.viewport().rect()
        viewport_top = self.verticalScrollBar().value()
        viewport_bottom = viewport_top + viewport_rect.height()
        margin = 300

        for widget in self._group_widgets:
            widget_top = widget.y()
            widget_bottom = widget_top + widget.height()
            if widget_bottom >= (viewport_top - margin) and widget_top <= (viewport_bottom + margin):
                widget.load_visible()
            else:
                widget.unload()
