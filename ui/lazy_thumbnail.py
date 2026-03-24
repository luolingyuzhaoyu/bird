from PySide6.QtWidgets import QLabel
from PySide6.QtCore import Signal, Qt, QSize, QRect
from PySide6.QtGui import QPixmap, QPainter, QColor, QPen, QBrush, QFont


class LazyThumbnail(QLabel):
    """QLabel that lazy-loads its thumbnail with a checkbox overlay."""
    clicked = Signal(str)  # emits image path
    double_clicked = Signal(str)  # emits image path on double-click
    check_toggled = Signal(str, bool)  # (path, checked)

    def __init__(self, image_path: str, thumb_size: QSize = QSize(180, 135),
                 cache=None, parent=None):
        super().__init__(parent)
        self.image_path = image_path
        self.thumb_size = thumb_size
        self._cache = cache
        self._loaded = False
        self._checked = False
        self._greyed = False
        self._is_best = False
        self._sharpness = 0.0
        self.setFixedSize(thumb_size)
        self.setAlignment(Qt.AlignCenter)
        self._update_border()
        self.setCursor(Qt.PointingHandCursor)
        fname = image_path.split('/')[-1].split('\\')[-1]
        self.setToolTip(fname)

    def _update_border(self):
        if self._greyed:
            self.setStyleSheet(
                "QLabel { background: #2a2a3a; border-radius: 6px; "
                "border: 2px solid #585b70; }"
            )
        elif self._checked:
            self.setStyleSheet(
                "QLabel { background: #363647; border-radius: 6px; "
                "border: 3px solid #a6e3a1; }"
            )
        else:
            self.setStyleSheet(
                "QLabel { background: #363647; border-radius: 6px; "
                "border: 2px solid #45475a; }"
            )

    def set_checked(self, checked: bool):
        self._checked = checked
        self._update_border()
        self.update()

    def is_checked(self) -> bool:
        return self._checked

    def set_best(self, is_best: bool):
        self._is_best = is_best

    def set_sharpness(self, val: float):
        self._sharpness = val

    def set_greyed_out(self, greyed: bool):
        self._greyed = greyed
        self._update_border()
        if greyed:
            self.setEnabled(False)
        self.update()

    def try_load(self):
        """Load thumbnail if not already loaded."""
        if self._loaded:
            return
        size_key = (self.thumb_size.width(), self.thumb_size.height())
        if self._cache:
            cached = self._cache.get(self.image_path, size_key)
            if cached:
                self.setPixmap(cached)
                self._loaded = True
                return
        pixmap = QPixmap(self.image_path)
        if pixmap.isNull():
            # Try RAW loading
            try:
                from core.image_loader import load_as_pil
                from PySide6.QtGui import QImage
                pil_img = load_as_pil(self.image_path)
                pil_img.thumbnail((self.thumb_size.width() * 2, self.thumb_size.height() * 2))
                data = pil_img.tobytes("raw", "RGB")
                qimg = QImage(data, pil_img.width, pil_img.height,
                              3 * pil_img.width, QImage.Format_RGB888)
                pixmap = QPixmap.fromImage(qimg)
            except Exception:
                self.setText("?")
                self._loaded = True
                return
        scaled = pixmap.scaled(self.thumb_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        if self._cache:
            self._cache.put(self.image_path, size_key, scaled)
        self.setPixmap(scaled)
        self._loaded = True

    def unload(self):
        """Release pixmap to save memory."""
        self.clear()
        self._loaded = False

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            # Toggle check state
            self._checked = not self._checked
            self._update_border()
            self.update()
            self.check_toggled.emit(self.image_path, self._checked)
            self.clicked.emit(self.image_path)
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.double_clicked.emit(self.image_path)
        super().mouseDoubleClickEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()

        # Draw checkbox circle in top-right corner
        cx, cy, r = w - 20, 14, 10
        if self._checked:
            painter.setBrush(QBrush(QColor("#a6e3a1")))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(cx - r, cy - r, r * 2, r * 2)
            # Checkmark
            painter.setPen(QPen(QColor("#1e1e2e"), 2))
            painter.drawLine(cx - 4, cy, cx - 1, cy + 3)
            painter.drawLine(cx - 1, cy + 3, cx + 5, cy - 4)
        else:
            painter.setBrush(QBrush(QColor(0, 0, 0, 120)))
            painter.setPen(QPen(QColor("#a6adc8"), 1.5))
            painter.drawEllipse(cx - r, cy - r, r * 2, r * 2)

        # Best badge in top-left
        if self._is_best:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor("#a6e3a1")))
            painter.drawRoundedRect(4, 4, 36, 18, 4, 4)
            painter.setPen(QColor("#1e1e2e"))
            painter.setFont(QFont("Segoe UI", 8, QFont.Bold))
            painter.drawText(QRect(4, 4, 36, 18), Qt.AlignCenter, "最佳")

        # Sharpness score at bottom-right
        if self._sharpness > 0:
            text = f"{self._sharpness:.0f}"
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(0, 0, 0, 140)))
            painter.drawRoundedRect(w - 40, h - 20, 36, 16, 3, 3)
            painter.setPen(QColor("#cdd6f4"))
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(QRect(w - 40, h - 20, 36, 16), Qt.AlignCenter, text)

        # Greyed overlay
        if self._greyed:
            painter.setBrush(QBrush(QColor(0, 0, 0, 150)))
            painter.setPen(Qt.NoPen)
            painter.drawRect(0, 0, w, h)
            painter.setPen(QColor("#f38ba8"))
            painter.setFont(QFont("Segoe UI", 10))
            painter.drawText(self.rect(), Qt.AlignCenter, "已移除")

        painter.end()
