import os
from PySide6.QtWidgets import QWidget, QLabel, QPushButton, QHBoxLayout, QVBoxLayout
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap, QPainter, QColor, QKeyEvent, QPen


class ImagePreviewOverlay(QWidget):
    """Full-window overlay for previewing images in a group with check support."""
    check_toggled = Signal(str, bool)  # (path, checked) — sync back to thumbnails
    closed = Signal()  # notify when overlay closes

    def __init__(self, parent=None):
        super().__init__(parent)
        self._group_data = []  # list of (path, sharpness, is_best)
        self._current_index = 0
        self._check_states = {}  # path -> bool
        self.setVisible(False)
        self.setFocusPolicy(Qt.StrongFocus)
        self._setup_ui()

    def _btn_style(self, bg="#45475a", hover="#585b70"):
        return (
            f"QPushButton {{ background: {bg}; color: #cdd6f4; border-radius: 6px; "
            f"padding: 6px 16px; font-size: 13px; border: none; }}"
            f"QPushButton:hover {{ background: {hover}; }}"
        )

    def _setup_ui(self):
        self.setStyleSheet("background: transparent;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ── Top toolbar ──
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(16, 12, 16, 8)
        toolbar.setSpacing(10)

        self._back_btn = QPushButton("← 返回")
        self._back_btn.setStyleSheet(self._btn_style())
        self._back_btn.clicked.connect(self.close_preview)
        toolbar.addWidget(self._back_btn)

        toolbar.addStretch()

        self._check_btn = QPushButton()
        self._check_btn.setMinimumWidth(100)
        self._check_btn.clicked.connect(self._toggle_check)
        toolbar.addWidget(self._check_btn)

        toolbar.addStretch()

        self._pos_label = QLabel()
        self._pos_label.setStyleSheet("color: #a6adc8; font-size: 13px; background: transparent;")
        toolbar.addWidget(self._pos_label)

        layout.addLayout(toolbar)

        # ── Main image area ──
        mid = QHBoxLayout()
        mid.setContentsMargins(40, 8, 40, 8)

        # Left arrow
        self._left_btn = QPushButton("◀")
        self._left_btn.setFixedSize(48, 48)
        self._left_btn.setStyleSheet(
            "QPushButton { background: rgba(255,255,255,0.1); color: #cdd6f4; "
            "border-radius: 24px; font-size: 20px; border: none; }"
            "QPushButton:hover { background: rgba(255,255,255,0.2); }"
        )
        self._left_btn.clicked.connect(self._prev)
        mid.addWidget(self._left_btn, alignment=Qt.AlignVCenter)

        # Image label
        self._image_label = QLabel()
        self._image_label.setAlignment(Qt.AlignCenter)
        self._image_label.setMinimumSize(200, 200)
        mid.addWidget(self._image_label, stretch=1)

        # Right arrow
        self._right_btn = QPushButton("▶")
        self._right_btn.setFixedSize(48, 48)
        self._right_btn.setStyleSheet(
            "QPushButton { background: rgba(255,255,255,0.1); color: #cdd6f4; "
            "border-radius: 24px; font-size: 20px; border: none; }"
            "QPushButton:hover { background: rgba(255,255,255,0.2); }"
        )
        self._right_btn.clicked.connect(self._next)
        mid.addWidget(self._right_btn, alignment=Qt.AlignVCenter)

        layout.addLayout(mid, stretch=1)

        # ── Bottom info bar ──
        self._info_bar = QLabel()
        self._info_bar.setAlignment(Qt.AlignCenter)
        self._info_bar.setFixedHeight(40)
        self._info_bar.setStyleSheet(
            "background: rgba(0,0,0,0.5); color: #cdd6f4; font-size: 13px; padding: 8px;"
        )
        layout.addWidget(self._info_bar)

    def show_preview(self, group_data: list, index: int = 0,
                     check_states: dict = None):
        """Open overlay. check_states: {path: bool} from thumbnails."""
        self._group_data = group_data
        self._current_index = index
        # Import check states from caller
        if check_states:
            self._check_states = dict(check_states)
        else:
            self._check_states = {p: b for p, s, b in group_data}
        self._update_display()
        self.setVisible(True)
        self.raise_()
        self.setFocus()

    def close_preview(self):
        self.setVisible(False)
        self.closed.emit()

    def _current_path(self):
        return self._group_data[self._current_index][0]

    def _is_current_checked(self):
        return self._check_states.get(self._current_path(), False)

    def _toggle_check(self):
        path = self._current_path()
        new_state = not self._is_current_checked()
        self._check_states[path] = new_state
        self.check_toggled.emit(path, new_state)
        self._update_display()

    def _update_check_btn(self):
        checked = self._is_current_checked()
        if checked:
            self._check_btn.setText("✅ 已选中")
            self._check_btn.setStyleSheet(self._btn_style(bg="#a6e3a1", hover="#b8f0b3")
                .replace("color: #cdd6f4", "color: #1e1e2e"))
        else:
            self._check_btn.setText("☐ 未选中")
            self._check_btn.setStyleSheet(self._btn_style(bg="#585b70", hover="#6c7086"))

    def _update_display(self):
        if not self._group_data:
            return
        path, sharpness, is_best = self._group_data[self._current_index]
        checked = self._is_current_checked()

        # Load image
        pixmap = QPixmap(path)
        if pixmap.isNull():
            try:
                from core.image_loader import load_as_pil
                from PySide6.QtGui import QImage
                pil_img = load_as_pil(path)
                pil_img.thumbnail((1600, 1200))
                data = pil_img.tobytes("raw", "RGB")
                qimg = QImage(data, pil_img.width, pil_img.height,
                              3 * pil_img.width, QImage.Format_RGB888)
                pixmap = QPixmap.fromImage(qimg)
            except Exception:
                self._image_label.setText("无法加载图片")
                self._update_check_btn()
                return

        # Scale to fit
        avail = self._image_label.size()
        max_w = min(avail.width(), 1600)
        max_h = min(avail.height(), 1200)
        scaled = pixmap.scaled(max_w, max_h, Qt.KeepAspectRatio, Qt.SmoothTransformation)

        # Green border if checked
        if checked:
            bordered = QPixmap(scaled.width() + 6, scaled.height() + 6)
            bordered.fill(QColor(0, 0, 0, 0))
            painter = QPainter(bordered)
            painter.setPen(QPen(QColor("#a6e3a1"), 3))
            painter.drawRect(1, 1, bordered.width() - 3, bordered.height() - 3)
            painter.drawPixmap(3, 3, scaled)
            painter.end()
            self._image_label.setPixmap(bordered)
        else:
            self._image_label.setPixmap(scaled)

        # Update check button
        self._update_check_btn()

        # Position label
        pos = f"{self._current_index + 1} / {len(self._group_data)}"
        self._pos_label.setText(pos)

        # Info bar
        fname = os.path.basename(path)
        best_tag = "  ⭐ 最佳" if is_best else ""
        check_tag = "  ✅ 已选" if checked else ""
        self._info_bar.setText(
            f"{fname}  |  清晰度: {sharpness:.1f}  |  {pos}{best_tag}{check_tag}"
        )

        # Arrow state
        self._left_btn.setEnabled(self._current_index > 0)
        self._right_btn.setEnabled(self._current_index < len(self._group_data) - 1)

    def _prev(self):
        if self._current_index > 0:
            self._current_index -= 1
            self._update_display()

    def _next(self):
        if self._current_index < len(self._group_data) - 1:
            self._current_index += 1
            self._update_display()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(17, 17, 27, 235))
        painter.end()
        super().paintEvent(event)

    def keyPressEvent(self, event: QKeyEvent):
        key = event.key()
        if key == Qt.Key_Escape:
            self.close_preview()
        elif key == Qt.Key_Left:
            self._prev()
        elif key == Qt.Key_Right:
            self._next()
        elif key in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self._toggle_check()
        else:
            super().keyPressEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            child = self.childAt(event.pos())
            if child is None or child == self:
                self.close_preview()
        super().mousePressEvent(event)
