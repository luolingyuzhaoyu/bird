# 扩展功能使用指南

## 方案1：插件化算法引擎

### 启用策略系统

```python
from engine import BurstGrouper, ScoringConfig
from core.feature_extractor import FeatureExtractor

config = ScoringConfig()
extractor = FeatureExtractor()

# 启用策略系统
grouper = BurstGrouper(config, extractor, use_strategy_system=True)
```

### 自定义策略

```python
from core.scoring_strategy import ScoringStrategy, StrategyRegistry

class CustomStrategy(ScoringStrategy):
    def compute_score(self, path_a, path_b, meta_a, meta_b, **kwargs):
        # 自定义评分逻辑
        return 0.8

    def get_name(self):
        return "自定义策略"

# 注册策略
StrategyRegistry.register("custom", CustomStrategy(), weight=0.2)
```

## 方案2：配置管理系统

### 加载预设

```python
from core.config_manager import ConfigManager

manager = ConfigManager()

# 列出所有预设
presets = manager.list_presets()
for preset in presets:
    print(f"{preset['name']}: {preset['description']}")

# 加载飞鸟连拍预设
config = manager.load_preset("bird_flight")
```

### 保存自定义预设

```python
from engine import ScoringConfig

config = ScoringConfig(
    similarity_threshold=0.75,
    time_interval_ms=300.0
)

manager.save_preset("my_preset", config, "我的自定义配置")
```

## 方案5：AI增强功能

### 启用AI插件

```python
from core.plugin_loader import PluginLoader

# 加载所有AI插件
plugins = PluginLoader.load_all_plugins()
print(f"已加载插件: {plugins}")

# 使用策略系统（AI插件已自动注册）
grouper = BurstGrouper(config, extractor, use_strategy_system=True)
```

### 卸载AI插件

```python
PluginLoader.unload_all_plugins()
```

## 方案7：元数据管理

### 批量添加关键词

```python
from core.metadata_editor import MetadataEditor

editor = MetadataEditor()

paths = ["photo1.jpg", "photo2.jpg"]
keywords = ["鸟类", "野生动物", "自然"]

result = editor.batch_update_keywords(paths, keywords)
print(f"成功: {result['success']}, 失败: {result['failed']}")
```

### 移除GPS信息

```python
result = editor.strip_gps(paths)
```

### 更新版权信息

```python
result = editor.update_copyright(
    paths,
    copyright_text="© 2026 摄影师姓名",
    author="摄影师姓名"
)
```

## UI集成示例

### 在主窗口中添加元数据面板

```python
from ui.metadata_panel import MetadataPanel

# 在右侧面板添加标签页
metadata_panel = MetadataPanel()
right_panel.addTab(metadata_panel, "元数据")

# 当用户选择照片时更新
def on_selection_changed(selected_paths):
    metadata_panel.set_selected_paths(selected_paths)
```
