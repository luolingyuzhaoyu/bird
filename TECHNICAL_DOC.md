# BirdBurst Studio 技术说明文档

## 1. 项目概述

BirdBurst Studio 是一款面向鸟类摄影师的连拍照片智能筛选工具。它自动分析一组连拍照片，通过多维相似度评分将照片分组，并在每组中按清晰度排序，帮助摄影师快速从数百张连拍中挑选出最佳照片。

核心能力：
- 支持 CR3/CR2/NEF/ARW 等 20+ 种 RAW 格式及常见图片格式
- 四维相似度评分：时间间隔 + SSIM 结构相似 + 感知哈希 + 深度特征
- 拉普拉斯方差清晰度排序
- 可视化分组浏览、勾选保留、批量清理

---

## 2. 技术栈

| 层级 | 技术 | 用途 |
|------|------|------|
| GUI 框架 | PySide6 (Qt 6) | 界面渲染、信号槽通信 |
| 图像处理 | OpenCV, Pillow, rawpy | 图片加载、灰度转换、RAW 解码 |
| 相似度计算 | scikit-image, imagehash, scipy | SSIM、感知哈希、余弦相似度 |
| 深度特征 | ONNX Runtime + MobileNetV3-Small | 语义级图像特征提取 |
| EXIF 读取 | pyexiv2 | 拍摄参数提取（快门、ISO、光圈等） |

Python 版本要求：>= 3.10

---

## 3. 项目结构

```
birdburst-studio/
├── main.py                     # 应用入口
├── engine.py                   # 评分引擎（分组 + 排序）
├── run.bat                     # Windows 启动脚本
├── pyproject.toml              # 项目元数据
├── requirements.txt            # 依赖清单
├── resources/
│   └── mobilenetv3_small.onnx  # MobileNetV3 预训练模型
├── core/                       # 核心算法模块
│   ├── image_loader.py         # 统一图片加载（PIL / RAW）
│   ├── exif_reader.py          # EXIF 时间戳与参数提取
│   ├── similarity.py           # SSIM / pHash / 余弦相似度
│   ├── sharpness.py            # 拉普拉斯方差清晰度
│   ├── feature_extractor.py    # ONNX 深度特征提取
│   └── model_manager.py        # 模型下载与管理
├── workers/
│   └── analysis_worker.py      # QThread 后台分析线程
├── utils/
│   ├── image_cache.py          # LRU 缩略图缓存（200MB 上限）
│   └── file_ops.py             # 文件移动操作
└── ui/                         # 界面模块
    ├── main_window.py          # 主窗口（三栏布局 + 信号协调）
    ├── left_panel.py           # 左栏：参数控制面板
    ├── center_panel.py         # 中栏：分组卡片滚动区
    ├── right_panel.py          # 右栏：EXIF 详情 + 操作按钮
    ├── group_widget.py         # 单个分组卡片（网格缩略图）
    ├── lazy_thumbnail.py       # 懒加载缩略图（含勾选覆盖层）
    ├── image_preview.py        # 全屏预览浮层
    └── styles.py               # Catppuccin 暗色主题样式表
```

---

## 4. 核心算法

### 4.1 多维相似度评分

引擎对相邻照片计算四个维度的相似度，加权合并为综合分数：

```
综合分数 = (w_time × S_time + w_ssim × S_ssim + w_phash × S_phash + w_feat × S_feat) / Σw
```

| 维度 | 算法 | 权重(默认) | 说明 |
|------|------|-----------|------|
| 时间间隔 | `exp(-Δt / interval_ms)` | 0.30 | 指数衰减，连拍间隔越短分数越高 |
| SSIM | scikit-image structural_similarity | 0.25 | 中心裁剪区域的结构相似度 |
| 感知哈希 | `1 - hamming_distance / 64` | 0.20 | DCT 感知哈希的归一化汉明距离 |
| 深度特征 | MobileNetV3 余弦相似度 | 0.25 | 语义级特征向量的余弦距离 |

当 ONNX 模型不可用时，自动退化为三维评分（排除深度特征，权重重新归一化）。

### 4.2 分组策略

采用贪心顺序分组：按拍摄时间排序后，依次将每张照片与当前组最后一张比较。综合分数 ≥ 阈值则归入同组，否则开启新组。

### 4.3 清晰度排序

每组内使用拉普拉斯方差（Laplacian Variance）评估清晰度：

```python
score = cv2.Laplacian(gray_image, cv2.CV_64F).var()
```

方差越大表示边缘越锐利，即越清晰。每组中分数最高的标记为"最佳"。

### 4.4 时间间隔滑块（对数刻度）

滑块内部值 0–1000 通过对数映射到 10ms–30000ms：

```python
value_ms = 10 × 3000^(slider / 1000)
```

这使得低区间（10–500ms 连拍常用范围）有更精细的控制，高区间（5s–30s）也可覆盖。

---

## 5. 界面架构

### 5.1 三栏布局

```
┌──────────┬────────────────────────┬──────────┐
│ LeftPanel│     CenterPanel        │RightPanel│
│          │                        │          │
│ 文件夹选择│  ┌──────────────────┐  │ EXIF 详情 │
│ 参数滑块  │  │  GroupWidget #1  │  │          │
│ 开始/取消 │  │  [缩略图网格]     │  │ 分组操作  │
│ 进度条    │  └──────────────────┘  │          │
│ 统计摘要  │  ┌──────────────────┐  │ 批量清理  │
│          │  │  GroupWidget #2  │  │          │
│          │  │  [缩略图网格]     │  │          │
│          │  └──────────────────┘  │          │
└──────────┴────────────────────────┴──────────┘
```

### 5.2 分组卡片（GroupWidget）

每个分组以卡片形式展示，包含：
- 头部栏：照片数量 + "仅选最佳" / "全选" / "删除未选" 按钮
- 状态行：已选 X 张，未选 Y 张
- 4 列网格：180×135 缩略图，每张带勾选圆圈、最佳标签、清晰度分数
- 单击缩略图切换勾选状态
- 双击缩略图打开全屏预览

### 5.3 缩略图（LazyThumbnail）

每张缩略图是一个自绘 QLabel，通过 `paintEvent` 叠加：
- 右上角：勾选圆圈（绿色实心 ✓ / 灰色空心 ○）
- 左上角：绿色"最佳"标签（仅最清晰的一张）
- 右下角：清晰度分数
- 已删除状态：半透明黑色遮罩 + "已移除"文字

支持 RAW 文件的缩略图加载：QPixmap 失败时回退到 `load_as_pil` → PIL → QImage → QPixmap 管线。

### 5.4 全屏预览浮层（ImagePreviewOverlay）

覆盖整个主窗口的半透明浮层（rgba(17,17,27,0.92)），提供：
- 顶部工具栏："← 返回" 按钮 + 勾选/取消按钮 + 位置指示
- 中央大图：按窗口等比缩放（上限 1600×1200），已勾选显示绿色边框
- 左右箭头导航
- 底部信息栏：文件名 | 清晰度分数 | 位置 | 最佳/已选标签
- 键盘操作：← → 翻页，空格/回车切换勾选，ESC 返回
- 勾选状态实时同步回主界面缩略图

---

## 6. 数据流

### 6.1 分析流程

```
用户点击"开始分析"
  → LeftPanel 发射 start_analysis(folder, threshold, time_interval, center_ratio)
  → MainWindow 创建 AnalysisWorker(QThread)
  → Worker 四阶段流水线：
      Phase 1 (0%)    : scan_folder → 扫描支持的图片文件
      Phase 2 (0-60%) : extract_all_metadata → 提取时间戳、pHash、深度特征
      Phase 3 (60-80%): group_images → 贪心分组
      Phase 4 (80-100%): rank_sharpness → 每组清晰度排序
  → 每完成一组发射 group_ready → CenterPanel.add_group → 创建 GroupWidget
  → 全部完成发射 finished → 显示统计摘要
```

### 6.2 信号链路

```
LazyThumbnail.check_toggled ──→ GroupWidget._on_check_toggled ──→ 更新状态行
LazyThumbnail.double_clicked ──→ GroupWidget._on_thumb_double_clicked
  ──→ GroupWidget.preview_requested ──→ CenterPanel.preview_requested
  ──→ MainWindow._on_preview_requested ──→ 打开 ImagePreviewOverlay

ImagePreviewOverlay.check_toggled ──→ MainWindow._on_preview_check_toggled
  ──→ 同步回 LazyThumbnail.set_checked + GroupWidget._update_status

GroupWidget.delete_unchecked ──→ CenterPanel.delete_unchecked
  ──→ MainWindow._on_delete_unchecked_group ──→ 确认框 → move_to_pending_delete

RightPanel.batch_cleanup_requested ──→ MainWindow._on_batch_cleanup
  ──→ 汇总所有组未勾选照片 → 确认框 → 批量移动 → 灰显缩略图
```

---

## 7. 性能优化

| 策略 | 实现 | 效果 |
|------|------|------|
| 懒加载 | CenterPanel 监听滚动事件，仅加载可视区域 ±300px 内的缩略图 | 大量分组时不卡顿 |
| LRU 缓存 | ImageCache 按 (路径, 尺寸) 缓存 QPixmap，200MB 上限自动淘汰 | 避免重复解码 |
| 后台线程 | AnalysisWorker 在 QThread 中运行全部计算 | UI 保持响应 |
| RAW 半尺寸 | rawpy 使用 `half_size=True` 解码 | RAW 加载速度翻倍 |
| 可取消 | Worker 每阶段检查 `_is_cancelled` 标志 | 随时中断分析 |

---

## 8. 文件操作

"删除"操作实际是将文件移动到源文件夹下的 `_pending_delete/` 子目录，不会真正删除。每个文件独立处理错误，单个失败不影响其余文件。

---

## 9. 主题样式

采用 Catppuccin Mocha 配色方案：

| 用途 | 色值 |
|------|------|
| 背景 | `#1e1e2e` |
| 文字 | `#cdd6f4` |
| 主色调（蓝） | `#89b4fa` |
| 成功（绿） | `#a6e3a1` |
| 危险（红） | `#f38ba8` |
| 卡片背景 | `#2d2d3d` |
| 次要文字 | `#a6adc8` |

按钮圆角 8px，滑块手柄 18px，进度条渐变色，滚动条 6px 悬停变宽。

---

## 10. 依赖安装

```bash
pip install PySide6>=6.6 opencv-python-headless>=4.8 numpy>=1.24 \
    scikit-image>=0.21 Pillow>=10.0 onnxruntime>=1.16 imagehash>=4.3 scipy>=1.11

# 可选（RAW 支持 + EXIF 读取）
pip install rawpy>=0.20 pyexiv2>=2.10
```

---

## 11. 启动方式

```bash
# 方式一：直接运行
python main.py

# 方式二：Windows 批处理
run.bat
```

首次启动会提示下载 MobileNetV3 模型（约 8MB），跳过则不使用深度特征分组。
