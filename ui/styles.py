def get_stylesheet() -> str:
    """Return a comprehensive QSS dark-mode stylesheet string."""
    return """
    /* ── Base Widgets ── */
    QMainWindow, QWidget {
        background-color: #1e1e2e;
        color: #cdd6f4;
        font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
        font-size: 13px;
    }

    QLabel {
        background-color: transparent;
        color: #cdd6f4;
    }

    QLabel#heroBadge {
        background-color: #a6e3a1;
        color: #1e1e2e;
        font-weight: bold;
        border-radius: 4px;
        padding: 2px 8px;
    }

    /* ── Buttons ── */
    QPushButton {
        background-color: #89b4fa;
        color: #ffffff;
        border: none;
        border-radius: 8px;
        padding: 8px 20px;
        font-weight: 500;
    }
    QPushButton:hover {
        background-color: #a6c8ff;
    }
    QPushButton:pressed {
        background-color: #7ba3e8;
    }
    QPushButton:disabled {
        background-color: #45475a;
        color: #a6adc8;
    }

    QPushButton#dangerButton {
        background-color: #f38ba8;
    }
    QPushButton#dangerButton:hover {
        background-color: #f5a0b8;
    }
    QPushButton#dangerButton:pressed {
        background-color: #e07a96;
    }

    QPushButton#successButton {
        background-color: #a6e3a1;
        color: #1e1e2e;
        font-weight: bold;
    }
    QPushButton#successButton:hover {
        background-color: #b8f0b3;
    }
    QPushButton#successButton:pressed {
        background-color: #8fd18a;
    }
    QPushButton#successButton:disabled {
        background-color: #45475a;
        color: #a6adc8;
    }

    /* ── Cards / Frames ── */
    QFrame#groupCard {
        background-color: #2d2d3d;
        border: 1px solid #45475a;
        border-radius: 8px;
    }

    /* ── Text Edit ── */
    QTextEdit {
        background-color: #363647;
        color: #cdd6f4;
        border: 1px solid #45475a;
        border-radius: 4px;
        padding: 4px;
        selection-background-color: #89b4fa;
        selection-color: #1e1e2e;
    }

    /* ── Slider ── */
    QSlider::groove:horizontal {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 #45475a, stop:1 #89b4fa);
        height: 6px;
        border-radius: 3px;
    }
    QSlider::handle:horizontal {
        background-color: #89b4fa;
        width: 18px;
        height: 18px;
        margin: -6px 0;
        border-radius: 9px;
    }
    QSlider::handle:horizontal:hover {
        background-color: #a6c8ff;
    }

    /* ── Progress Bar ── */
    QProgressBar {
        background-color: #363647;
        border: none;
        border-radius: 4px;
        height: 8px;
        text-align: center;
        color: #cdd6f4;
    }
    QProgressBar::chunk {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 #89b4fa, stop:1 #a6e3a1);
        border-radius: 4px;
    }

    /* ── Scroll Area & Scroll Bar ── */
    QScrollArea {
        background-color: transparent;
        border: none;
    }

    QScrollBar:vertical {
        background-color: #1e1e2e;
        width: 6px;
        margin: 0;
        border: none;
    }
    QScrollBar::handle:vertical {
        background-color: #585b70;
        min-height: 30px;
        border-radius: 3px;
    }
    QScrollBar::handle:vertical:hover {
        background-color: #89b4fa;
        width: 10px;
    }
    QScrollBar::add-line:vertical,
    QScrollBar::sub-line:vertical,
    QScrollBar::add-page:vertical,
    QScrollBar::sub-page:vertical {
        background: none;
        height: 0;
        border: none;
    }

    QScrollBar:horizontal {
        background-color: #1e1e2e;
        height: 6px;
        margin: 0;
        border: none;
    }
    QScrollBar::handle:horizontal {
        background-color: #585b70;
        min-width: 30px;
        border-radius: 3px;
    }
    QScrollBar::handle:horizontal:hover {
        background-color: #89b4fa;
    }
    QScrollBar::add-line:horizontal,
    QScrollBar::sub-line:horizontal,
    QScrollBar::add-page:horizontal,
    QScrollBar::sub-page:horizontal {
        background: none;
        width: 0;
        border: none;
    }

    /* ── Splitter ── */
    QSplitter::handle {
        background-color: #45475a;
    }
    QSplitter::handle:horizontal {
        width: 1px;
    }
    QSplitter::handle:vertical {
        height: 1px;
    }

    /* ── Grid EXIF labels ── */
    QLabel#exifKey {
        color: #a6adc8;
        font-size: 11px;
    }
    QLabel#exifValue {
        color: #cdd6f4;
        font-size: 11px;
    }
    """
