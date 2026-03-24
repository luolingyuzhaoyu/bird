"""Quick startup test."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("测试应用启动...")

try:
    from PySide6.QtWidgets import QApplication
    from ui.main_window import MainWindow

    app = QApplication.instance() or QApplication(sys.argv)
    window = MainWindow()

    print("[OK] 主窗口创建成功")
    print(f"[OK] 左侧面板预设数量: {window.left_panel.preset_combo.count()}")
    print(f"[OK] AI开关存在: {hasattr(window.left_panel, 'ai_checkbox')}")
    print(f"[OK] 元数据面板存在: {hasattr(window.right_panel, 'metadata_panel')}")
    print("\n✅ 应用启动测试通过！")

except Exception as e:
    print(f"[FAIL] 启动失败: {e}")
    import traceback
    traceback.print_exc()
