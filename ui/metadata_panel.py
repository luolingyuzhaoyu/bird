"""Metadata editing panel UI."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton,
    QTextEdit, QGroupBox, QMessageBox
)
from PySide6.QtCore import Signal
from core.metadata_editor import MetadataEditor


class MetadataPanel(QWidget):
    """Panel for editing image metadata."""

    metadata_updated = Signal()

    def __init__(self):
        super().__init__()
        self.editor = MetadataEditor()
        self.current_paths = []
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # Keywords section
        keywords_group = QGroupBox("关键词")
        keywords_layout = QVBoxLayout()

        self.keywords_input = QLineEdit()
        self.keywords_input.setPlaceholderText("输入关键词，用逗号分隔")
        keywords_layout.addWidget(self.keywords_input)

        self.add_keywords_btn = QPushButton("添加关键词到所选照片")
        self.add_keywords_btn.clicked.connect(self._on_add_keywords)
        keywords_layout.addWidget(self.add_keywords_btn)

        keywords_group.setLayout(keywords_layout)
        layout.addWidget(keywords_group)

        # Copyright section
        copyright_group = QGroupBox("版权信息")
        copyright_layout = QVBoxLayout()

        self.author_input = QLineEdit()
        self.author_input.setPlaceholderText("作者名称")
        copyright_layout.addWidget(QLabel("作者:"))
        copyright_layout.addWidget(self.author_input)

        self.copyright_input = QLineEdit()
        self.copyright_input.setPlaceholderText("版权声明")
        copyright_layout.addWidget(QLabel("版权:"))
        copyright_layout.addWidget(self.copyright_input)

        self.update_copyright_btn = QPushButton("更新版权信息")
        self.update_copyright_btn.clicked.connect(self._on_update_copyright)
        copyright_layout.addWidget(self.update_copyright_btn)

        copyright_group.setLayout(copyright_layout)
        layout.addWidget(copyright_group)

        # Privacy section
        privacy_group = QGroupBox("隐私保护")
        privacy_layout = QVBoxLayout()

        self.strip_gps_btn = QPushButton("移除GPS位置信息")
        self.strip_gps_btn.clicked.connect(self._on_strip_gps)
        privacy_layout.addWidget(self.strip_gps_btn)

        privacy_group.setLayout(privacy_layout)
        layout.addWidget(privacy_group)

        layout.addStretch()

    def set_selected_paths(self, paths: list):
        """Set currently selected image paths."""
        self.current_paths = paths

    def _on_add_keywords(self):
        if not self.current_paths:
            QMessageBox.warning(self, "提示", "请先选择照片")
            return

        keywords_text = self.keywords_input.text().strip()
        if not keywords_text:
            QMessageBox.warning(self, "提示", "请输入关键词")
            return

        keywords = [k.strip() for k in keywords_text.split(",") if k.strip()]
        result = self.editor.batch_update_keywords(self.current_paths, keywords)

        if "error" in result:
            QMessageBox.warning(self, "错误", result["error"])
        else:
            QMessageBox.information(
                self, "完成",
                f"成功: {result['success']} 张\n失败: {result['failed']} 张"
            )
            self.metadata_updated.emit()

    def _on_update_copyright(self):
        if not self.current_paths:
            QMessageBox.warning(self, "提示", "请先选择照片")
            return

        copyright_text = self.copyright_input.text().strip()
        author = self.author_input.text().strip()

        if not copyright_text:
            QMessageBox.warning(self, "提示", "请输入版权信息")
            return

        result = self.editor.update_copyright(self.current_paths, copyright_text, author)

        if "error" in result:
            QMessageBox.warning(self, "错误", result["error"])
        else:
            QMessageBox.information(
                self, "完成",
                f"成功: {result['success']} 张\n失败: {result['failed']} 张"
            )
            self.metadata_updated.emit()

    def _on_strip_gps(self):
        if not self.current_paths:
            QMessageBox.warning(self, "提示", "请先选择照片")
            return

        reply = QMessageBox.question(
            self, "确认",
            f"确定要移除 {len(self.current_paths)} 张照片的GPS信息吗？",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            result = self.editor.strip_gps(self.current_paths)

            if "error" in result:
                QMessageBox.warning(self, "错误", result["error"])
            else:
                QMessageBox.information(
                    self, "完成",
                    f"成功: {result['success']} 张\n失败: {result['failed']} 张"
                )
                self.metadata_updated.emit()
