from PySide6.QtCore import QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QLabel


class LazyThumbnail(QLabel):
    """QLabel that lazy-loads its thumbnail with selection and ROI overlays."""

    clicked = Signal(str)
    double_clicked = Signal(str)
    check_toggled = Signal(str, bool)

    def __init__(self, image_path: str, thumb_size: QSize = QSize(180, 135), cache=None, parent=None):
        super().__init__(parent)
        self.image_path = image_path
        self.thumb_size = thumb_size
        self._cache = cache
        self._loaded = False
        self._checked = False
        self._greyed = False
        self._is_best = False
        self._sharpness = 0.0
        self._bird_bbox = None
        self._image_size = None
        self.setFixedSize(thumb_size)
        self.setAlignment(Qt.AlignCenter)
        self._update_border()
        self.setCursor(Qt.PointingHandCursor)
        fname = image_path.split("/")[-1].split("\\")[-1]
        self.setToolTip(fname)

    def _update_border(self):
        if self._greyed:
            self.setStyleSheet(
                "QLabel { background: #2a2a3a; border-radius: 6px; border: 2px solid #585b70; }"
            )
        elif self._checked:
            self.setStyleSheet(
                "QLabel { background: #363647; border-radius: 6px; border: 3px solid #a6e3a1; }"
            )
        else:
            self.setStyleSheet(
                "QLabel { background: #363647; border-radius: 6px; border: 2px solid #45475a; }"
            )

    def set_checked(self, checked: bool):
        self._checked = checked
        self._update_border()
        self.update()

    def is_checked(self) -> bool:
        return self._checked

    def set_best(self, is_best: bool):
        self._is_best = is_best

    def set_sharpness(self, value: float):
        self._sharpness = value

    def set_detection_box(self, bbox, image_size):
        self._bird_bbox = bbox
        self._image_size = image_size
        self.update()

    def set_greyed_out(self, greyed: bool):
        self._greyed = greyed
        self._update_border()
        if greyed:
            self.setEnabled(False)
        self.update()

    def try_load(self):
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
            try:
                from PySide6.QtGui import QImage
                from core.image_loader import load_as_pil

                pil_img = load_as_pil(self.image_path)
                pil_img.thumbnail((self.thumb_size.width() * 2, self.thumb_size.height() * 2))
                data = pil_img.tobytes("raw", "RGB")
                qimg = QImage(data, pil_img.width, pil_img.height, 3 * pil_img.width, QImage.Format_RGB888)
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
        self.clear()
        self._loaded = False

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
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

    def _draw_detection_box(self, painter: QPainter):
        pixmap = self.pixmap()
        if pixmap is None or pixmap.isNull() or not self._bird_bbox or not self._image_size:
            return

        image_w, image_h = self._image_size
        x1, y1, x2, y2 = self._bird_bbox
        draw_w = pixmap.width()
        draw_h = pixmap.height()
        offset_x = (self.width() - draw_w) / 2.0
        offset_y = (self.height() - draw_h) / 2.0
        scale_x = draw_w / max(image_w, 1)
        scale_y = draw_h / max(image_h, 1)

        rect = QRectF(
            offset_x + x1 * scale_x,
            offset_y + y1 * scale_y,
            max((x2 - x1) * scale_x, 2.0),
            max((y2 - y1) * scale_y, 2.0),
        )
        painter.setPen(QPen(QColor("#89b4fa"), 2))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(rect, 5, 5)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()
        self._draw_detection_box(painter)

        cx, cy, r = w - 20, 14, 10
        if self._checked:
            painter.setBrush(QBrush(QColor("#a6e3a1")))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(cx - r, cy - r, r * 2, r * 2)
            painter.setPen(QPen(QColor("#1e1e2e"), 2))
            painter.drawLine(cx - 4, cy, cx - 1, cy + 3)
            painter.drawLine(cx - 1, cy + 3, cx + 5, cy - 4)
        else:
            painter.setBrush(QBrush(QColor(0, 0, 0, 120)))
            painter.setPen(QPen(QColor("#a6adc8"), 1.5))
            painter.drawEllipse(cx - r, cy - r, r * 2, r * 2)

        if self._is_best:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor("#a6e3a1")))
            painter.drawRoundedRect(4, 4, 42, 18, 4, 4)
            painter.setPen(QColor("#1e1e2e"))
            painter.setFont(QFont("Segoe UI", 8, QFont.Bold))
            painter.drawText(QRect(4, 4, 42, 18), Qt.AlignCenter, "Best")

        if self._sharpness > 0:
            text = f"{self._sharpness:.0f}"
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(0, 0, 0, 140)))
            painter.drawRoundedRect(w - 46, h - 20, 42, 16, 3, 3)
            painter.setPen(QColor("#cdd6f4"))
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(QRect(w - 46, h - 20, 42, 16), Qt.AlignCenter, text)

        if self._greyed:
            painter.setBrush(QBrush(QColor(0, 0, 0, 150)))
            painter.setPen(Qt.NoPen)
            painter.drawRect(0, 0, w, h)
            painter.setPen(QColor("#f38ba8"))
            painter.setFont(QFont("Segoe UI", 10))
            painter.drawText(self.rect(), Qt.AlignCenter, "Moved")

        painter.end()
