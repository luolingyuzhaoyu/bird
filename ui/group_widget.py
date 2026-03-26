from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ui.lazy_thumbnail import LazyThumbnail


class GroupWidget(QFrame):
    """A card displaying one burst group as a grid of checkable thumbnails."""

    image_selected = Signal(str)
    group_selected = Signal(object)
    preview_requested = Signal(list, int)
    delete_unchecked = Signal(object)

    THUMB_SIZE = QSize(180, 135)
    GRID_COLS = 4

    def __init__(self, group_data: list, cache=None, metadata_by_path: dict | None = None, parent=None):
        super().__init__(parent)
        self.group_data = group_data
        self.metadata_by_path = metadata_by_path or {}
        self._cache = cache
        self.setObjectName("groupCard")
        self.setFrameShape(QFrame.StyledPanel)
        self._thumbnails: list[LazyThumbnail] = []
        self._setup_ui()
        self._apply_shadow()

    def _apply_shadow(self):
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 80))
        self.setGraphicsEffect(shadow)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        header_row = QHBoxLayout()
        header_row.setSpacing(8)

        count = len(self.group_data)
        detected_count = sum(
            1 for path, _, _ in self.group_data
            if self.metadata_by_path.get(path, {}).get("bird_bbox") is not None
        )

        self._header_label = QLabel(f"{count} photos")
        self._header_label.setStyleSheet("font-size: 13px; font-weight: bold; color: #cdd6f4;")
        header_row.addWidget(self._header_label)

        self._detection_label = QLabel(f"Bird ROI: {detected_count}/{count}")
        self._detection_label.setStyleSheet("color: #89b4fa; font-size: 11px;")
        header_row.addWidget(self._detection_label)

        header_row.addStretch()

        self._select_best_btn = QPushButton("Keep Best")
        self._select_best_btn.setFixedHeight(26)
        self._select_best_btn.setStyleSheet(
            "QPushButton { background: #45475a; color: #cdd6f4; border-radius: 4px; "
            "padding: 2px 10px; font-size: 11px; }"
            "QPushButton:hover { background: #585b70; }"
        )
        self._select_best_btn.clicked.connect(self._select_only_best)
        header_row.addWidget(self._select_best_btn)

        self._select_all_btn = QPushButton("Select All")
        self._select_all_btn.setFixedHeight(26)
        self._select_all_btn.setStyleSheet(
            "QPushButton { background: #45475a; color: #cdd6f4; border-radius: 4px; "
            "padding: 2px 10px; font-size: 11px; }"
            "QPushButton:hover { background: #585b70; }"
        )
        self._select_all_btn.clicked.connect(self._select_all)
        header_row.addWidget(self._select_all_btn)

        self._del_btn = QPushButton("Move Unchecked")
        self._del_btn.setFixedHeight(26)
        self._del_btn.setStyleSheet(
            "QPushButton { background: #f38ba8; color: #fff; border-radius: 4px; "
            "padding: 2px 10px; font-size: 11px; }"
            "QPushButton:hover { background: #f5a0b8; }"
        )
        self._del_btn.clicked.connect(lambda: self.delete_unchecked.emit(self))
        header_row.addWidget(self._del_btn)

        layout.addLayout(header_row)

        self._status_label = QLabel()
        self._status_label.setStyleSheet("color: #a6adc8; font-size: 11px;")
        layout.addWidget(self._status_label)

        grid_container = QWidget()
        self._grid = QGridLayout(grid_container)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(6)

        for i, (path, sharpness, is_best) in enumerate(self.group_data):
            thumb = LazyThumbnail(path, self.THUMB_SIZE, self._cache)
            thumb.set_checked(is_best)
            thumb.set_best(is_best)
            thumb.set_sharpness(sharpness)
            meta = self.metadata_by_path.get(path, {})
            thumb.set_detection_box(meta.get("bird_bbox"), meta.get("image_size"))
            thumb.clicked.connect(self._on_thumb_clicked)
            thumb.double_clicked.connect(self._on_thumb_double_clicked)
            thumb.check_toggled.connect(self._on_check_toggled)
            self._thumbnails.append(thumb)
            row, col = divmod(i, self.GRID_COLS)
            self._grid.addWidget(thumb, row, col)

        layout.addWidget(grid_container)
        self._update_status()

    def _update_status(self):
        n_checked = sum(1 for thumb in self._thumbnails if thumb.is_checked())
        n_total = len(self._thumbnails)
        n_unchecked = n_total - n_checked
        self._status_label.setText(f"Selected {n_checked}, unchecked {n_unchecked}")
        self._del_btn.setEnabled(n_unchecked > 0)

    def _select_only_best(self):
        for i, (_, _, is_best) in enumerate(self.group_data):
            self._thumbnails[i].set_checked(is_best)
        self._update_status()

    def _select_all(self):
        for thumb in self._thumbnails:
            thumb.set_checked(True)
        self._update_status()

    def _on_check_toggled(self, path: str, checked: bool):
        self._update_status()

    def _on_thumb_clicked(self, path: str):
        self.image_selected.emit(path)

    def _on_thumb_double_clicked(self, path: str):
        idx = next((i for i, (p, _, _) in enumerate(self.group_data) if p == path), 0)
        self.preview_requested.emit(self.group_data, idx)

    def load_visible(self):
        for thumb in self._thumbnails:
            thumb.try_load()

    def unload(self):
        for thumb in self._thumbnails:
            thumb.unload()

    def get_checked_paths(self) -> list[str]:
        return [thumb.image_path for thumb in self._thumbnails if thumb.is_checked()]

    def get_unchecked_paths(self) -> list[str]:
        return [
            thumb.image_path
            for thumb in self._thumbnails
            if not thumb.is_checked() and not thumb._greyed
        ]

    def get_non_selected_paths(self) -> list[str]:
        return self.get_unchecked_paths()

    def grey_out_paths(self, paths: set[str]):
        for thumb in self._thumbnails:
            if thumb.image_path in paths:
                thumb.set_greyed_out(True)
        self._update_status()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.group_selected.emit(self)
        super().mousePressEvent(event)
