"""Quick startup test."""

import os
import sys

os.environ["BIRDBURST_SKIP_MODEL_PROMPTS"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("Testing app startup...")

try:
    from PySide6.QtWidgets import QApplication
    from ui.main_window import MainWindow

    app = QApplication.instance() or QApplication(sys.argv)
    window = MainWindow()

    print("[OK] Main window created")
    print(f"[OK] Preset count: {window.left_panel.preset_combo.count()}")
    print(f"[OK] AI checkbox exists: {hasattr(window.left_panel, 'ai_checkbox')}")
    print(f"[OK] Metadata panel exists: {hasattr(window.right_panel, 'metadata_panel')}")
    print("\n[OK] Application startup test passed.")
except Exception as e:
    print(f"[FAIL] Startup failed: {e}")
    import traceback

    traceback.print_exc()
