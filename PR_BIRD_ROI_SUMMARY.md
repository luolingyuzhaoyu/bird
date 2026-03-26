# Bird ROI 功能变更总结

## 目标

本次改动将原有的“整图分析 -> 分组”流程升级为“鸟类 ROI 检测 -> ROI 优先分组”，让连拍鸟类筛选更聚焦主体，减少背景干扰带来的误分组。

## 核心能力

1. 新增鸟类检测模块（ONNX Runtime）
   - 新增 `core/bird_detector.py`
   - 基于 COCO `bird` 类（class id=14）筛选候选框
   - 支持 YOLO 常见输出格式解析、NMS 去重、置信度阈值过滤

2. 新增 ROI 处理工具
   - 新增 `core/roi_utils.py`
   - 提供边界裁剪、外扩、PIL/cv2 裁剪等通用能力

3. 分组评分升级为 ROI 优先
   - `engine.py` 与 `core/scoring_strategy.py` 升级
   - 只有当两张图都存在 ROI 时，才使用 ROI-vs-ROI 对比
   - 若任一图缺失 ROI，自动回退整图，保证稳定性
   - ROI 可参与 `SSIM`、`pHash`、深度特征和清晰度排序

4. 分析线程接入 ROI 元数据
   - `workers/analysis_worker.py` 增加元数据通路
   - 输出包含每组及全量 `bird_bbox / confidence / roi_sharpness` 等信息
   - 检测模型缺失或加载失败时自动降级，不阻塞主流程

5. UI 全链路可视化
   - `ui/lazy_thumbnail.py`：缩略图叠加检测框
   - `ui/image_preview.py`：预览页叠加检测框并显示检测信息
   - `ui/group_widget.py`：显示每组 ROI 检测覆盖情况
   - `ui/right_panel.py`：显示当前图片检测框、置信度与 ROI 清晰度
   - `ui/main_window.py`：接线 ROI 元数据与模型下载提示

6. 一键安装与自动恢复能力
   - 新增 `install_bird_roi.py`
   - 自动安装依赖、下载模型、校验模型可加载
   - 支持下载失败重试及镜像回退
   - 复用已安装模型，避免重复下载

## 新增文件

- `core/bird_detector.py`
- `core/roi_utils.py`
- `install_bird_roi.py`
- `test_bird_roi.py`
- `resources/yolo11n.onnx`

## 修改文件（主要）

- `engine.py`
- `workers/analysis_worker.py`
- `core/model_manager.py`
- `core/scoring_strategy.py`
- `core/feature_extractor.py`
- `core/similarity.py`
- `core/sharpness.py`
- `ui/main_window.py`
- `ui/center_panel.py`
- `ui/group_widget.py`
- `ui/lazy_thumbnail.py`
- `ui/image_preview.py`
- `ui/right_panel.py`
- `test_startup.py`
- `test_ui_integration.py`

## 兼容性与降级策略

- 检测模型不存在：自动回退为整图分析，不影响可用性
- 检测模型损坏/加载失败：运行时捕获异常并降级
- ROI 不完整场景：只在双方都有 ROI 时启用 ROI 比较，避免不公平对比

## 验证方式

已执行并通过以下验证：

- `test_bird_roi.py`（ROI 处理、检测输出解析、ROI 清晰度优先）
- `test_startup.py`（主窗口可启动）
- `test_ui_integration.py`（UI 集成项可用）

## 使用说明

### 一键安装 Bird ROI

```powershell
D:\ai\raw-photo\.venv\Scripts\python.exe D:\ai\raw-photo\install_bird_roi.py
```

### 启动应用

```powershell
D:\ai\raw-photo\.venv\Scripts\python.exe D:\ai\raw-photo\main.py
```

## 建议后续优化

1. 将 ROI 开关放到左侧参数面板，支持快速启停。
2. 针对多鸟场景增加主鸟选择策略（面积优先/中心优先/置信度优先可配置）。
3. 增加模型校验哈希，下载后自动比对，进一步提升可靠性。
