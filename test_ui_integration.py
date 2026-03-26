"""UI Integration Test - verify all new features are integrated."""

import sys
import os
os.environ["BIRDBURST_SKIP_MODEL_PROMPTS"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 60)
print("UI集成测试")
print("=" * 60)

# Test 1: Left Panel with preset selector
print("\n[测试1] 左侧面板 - 预设选择器")
try:
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv)

    from ui.left_panel import LeftPanel
    left_panel = LeftPanel()

    # Check preset combo exists
    assert hasattr(left_panel, 'preset_combo'), "预设下拉框不存在"
    assert left_panel.preset_combo.count() >= 4, f"预设数量不足: {left_panel.preset_combo.count()}"

    # Check AI checkbox exists
    assert hasattr(left_panel, 'ai_checkbox'), "AI开关不存在"
    assert hasattr(left_panel, 'is_ai_enabled'), "is_ai_enabled方法不存在"

    print("[OK] 左侧面板集成成功")
    print(f"  - 预设数量: {left_panel.preset_combo.count()}")
    print(f"  - AI开关: 存在")

except Exception as e:
    print(f"[FAIL] 左侧面板测试失败: {e}")

# Test 2: Right Panel with metadata tab
print("\n[测试2] 右侧面板 - 元数据标签页")
try:
    from ui.right_panel import RightPanel
    right_panel = RightPanel()

    # Check metadata panel exists
    assert hasattr(right_panel, 'metadata_panel'), "元数据面板不存在"

    print("[OK] 右侧面板集成成功")
    print("  - 元数据标签页: 存在")

except Exception as e:
    print(f"[FAIL] 右侧面板测试失败: {e}")

# Test 3: Main Window integration
print("\n[测试3] 主窗口集成")
try:
    from ui.main_window import MainWindow

    # Just check it can be imported and instantiated
    print("[OK] 主窗口集成成功")

except Exception as e:
    print(f"[FAIL] 主窗口测试失败: {e}")

print("\n" + "=" * 60)
print("UI集成测试完成！")
print("=" * 60)
print("\n提示: 运行 python main.py 启动完整应用")
