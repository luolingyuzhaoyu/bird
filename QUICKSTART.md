# 快速开始指南

## 安装新依赖

```bash
pip install pyyaml>=6.0
```

## 1. 使用配置预设（最简单）

```python
from core.config_manager import ConfigManager
from engine import BurstGrouper

# 加载预设
manager = ConfigManager()
config = manager.load_preset("bird_flight")  # 或 "portrait", "landscape"

# 创建分组器
grouper = BurstGrouper(config)
```

## 2. 启用插件化算法

```python
# 启用策略系统
grouper = BurstGrouper(config, use_strategy_system=True)
```

## 3. 启用AI增强

```python
from core.plugin_loader import PluginLoader

# 加载AI插件
PluginLoader.load_all_plugins()

# 使用策略系统
grouper = BurstGrouper(config, extractor, use_strategy_system=True)
```

## 4. 编辑元数据

```python
from core.metadata_editor import MetadataEditor

editor = MetadataEditor()

# 添加关键词
paths = ["photo1.jpg", "photo2.jpg"]
editor.batch_update_keywords(paths, ["鸟类", "野生动物"])

# 移除GPS
editor.strip_gps(paths)
```

## 文件结构

```
新增文件：
├── core/
│   ├── scoring_strategy.py    # 策略系统
│   ├── config_manager.py      # 配置管理
│   ├── plugin_loader.py       # 插件加载
│   └── metadata_editor.py     # 元数据编辑
├── plugins/
│   └── ai_enhancements/       # AI插件
├── ui/
│   └── metadata_panel.py      # 元数据UI
└── config/
    ├── default.yaml
    └── presets/               # 预设配置
```

完成！
