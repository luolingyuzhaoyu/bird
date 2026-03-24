"""Test script for new features."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 60)
print("测试新功能模块")
print("=" * 60)

# 测试1：配置管理系统
print("\n[测试1] 配置管理系统")
try:
    from core.config_manager import ConfigManager

    manager = ConfigManager()

    # 列出预设
    presets = manager.list_presets()
    print(f"[OK] 找到 {len(presets)} 个预设:")
    for p in presets:
        print(f"  - {p['name']}: {p['description']}")

    # 加载预设
    config = manager.load_preset("bird_flight")
    print(f"[OK] 加载飞鸟预设: 时间间隔={config.time_interval_ms}ms, 阈值={config.similarity_threshold}")

    print("[OK] 配置管理系统测试通过")
except Exception as e:
    print(f"[FAIL] 配置管理系统测试失败: {e}")

# 测试2：策略系统
print("\n[测试2] 插件化策略系统")
try:
    from core.scoring_strategy import (
        StrategyRegistry, TimeStrategy, SSIMStrategy,
        PHashStrategy, FeatureStrategy
    )

    # 注册策略
    StrategyRegistry.clear()
    StrategyRegistry.register("time", TimeStrategy(500.0), 0.3)
    StrategyRegistry.register("ssim", SSIMStrategy(0.6), 0.25)
    StrategyRegistry.register("phash", PHashStrategy(), 0.2)
    StrategyRegistry.register("feature", FeatureStrategy(), 0.25)

    strategies = StrategyRegistry.get_all()
    print(f"[OK] 注册了 {len(strategies)} 个策略:")
    for key, (strategy, weight) in strategies.items():
        print(f"  - {strategy.get_name()} (权重: {weight})")

    print("[OK] 策略系统测试通过")
except Exception as e:
    print(f"[FAIL] 策略系统测试失败: {e}")

# 测试3：插件加载器
print("\n[测试3] AI插件加载器")
try:
    from core.plugin_loader import PluginLoader

    plugins = PluginLoader.load_all_plugins()
    print(f"[OK] 加载了 {len(plugins)} 个AI插件: {plugins}")

    print("[OK] 插件加载器测试通过")
except Exception as e:
    print(f"[FAIL] 插件加载器测试失败: {e}")

# 测试4：元数据编辑器
print("\n[测试4] 元数据编辑器")
try:
    from core.metadata_editor import MetadataEditor

    editor = MetadataEditor()
    if editor.pyexiv2_available:
        print("[OK] pyexiv2 可用")
    else:
        print("[WARN] pyexiv2 未安装，元数据编辑功能将不可用")

    print("[OK] 元数据编辑器测试通过")
except Exception as e:
    print(f"[FAIL] 元数据编辑器测试失败: {e}")

# 测试5：集成测试
print("\n[测试5] 集成测试")
try:
    from engine import BurstGrouper, ScoringConfig
    from core.config_manager import ConfigManager

    manager = ConfigManager()
    config = manager.load_preset("bird_flight")

    # 测试传统模式
    grouper1 = BurstGrouper(config, use_strategy_system=False)
    print("[OK] 传统模式创建成功")

    # 测试策略模式
    grouper2 = BurstGrouper(config, use_strategy_system=True)
    print("[OK] 策略模式创建成功")

    print("[OK] 集成测试通过")
except Exception as e:
    print(f"[FAIL] 集成测试失败: {e}")

print("\n" + "=" * 60)
print("所有测试完成！")
print("=" * 60)
