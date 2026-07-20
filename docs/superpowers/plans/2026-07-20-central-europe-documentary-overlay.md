# 中欧三国风华纪录片浮层 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将中欧三国风华视频的固定前景从大面积金色卖点板改成高透明纪录片字幕浮层，同时保留现有背景视频、音频和 98px 单行口播字幕。

**Architecture:** 继续使用 Pillow 生成一张 1080×1920 RGBA 固定前景图。上半部分沿用现有产品信息，下半部分改成透明黑色渐变和四组固定章节文字；生成后上传为新的 ChatCut 图片资产，在复制的时间轴中原位替换 V2 前景图。

**Tech Stack:** Python 3、Pillow、ChatCut 时间轴、FFmpeg/ffprobe。

## Global Constraints

- 背景视频可见区域不少于 70%。
- 不使用四宫格卡片、大面积黄色区域或不透明黑底。
- 四组卖点固定显示，不做左右交错或分时动画。
- 口播字幕保持 98px、单行显示。
- 成片为 1080×1920、30fps、H.264 MP4。
- 当前目录不是 Git 仓库，不执行提交步骤。

---

### Task 1: 生成纪录片风格固定前景

**Files:**
- Modify: `C:/Users/49167/Documents/视频号剪辑/travel-poster-video/central-europe-13d/build_overlay_reference_style.py`
- Create: `C:/Users/49167/Documents/视频号剪辑/travel-poster-video/central-europe-13d/中欧三国风华_参考片同款前景_v7_纪录片浮层版.png`

**Interfaces:**
- Consumes: 已有 1080×1920 产品信息排版及固定卖点文案。
- Produces: `build_overlay() -> PIL.Image.Image`，输出透明 RGBA PNG。

- [ ] **Step 1: 替换底部面板绘制逻辑**

保留标题、团期、标签和基础保障绘制代码；删除 `PANEL_GOLD` 大色块、表格线和等宽栏位。新增由 y=1060 到 y=1920、Alpha 由约 18% 递增至 42% 的黑色渐变。

- [ ] **Step 2: 添加纪录片章节绘制函数**

实现固定左对齐章节：金色小序号/短线、白色标题、白色正文、指定金色关键词、轻微黑色阴影。左右安全边距为 48px，四组内容结束位置低于 y=1760。

- [ ] **Step 3: 生成并检查 PNG**

Run:

```powershell
python "C:\Users\49167\Documents\视频号剪辑\travel-poster-video\central-europe-13d\build_overlay_reference_style.py"
```

Expected: 输出 `中欧三国风华_参考片同款前景_v7_纪录片浮层版.png`，尺寸 1080×1920，背景为 RGBA 透明。

### Task 2: 在复制时间轴中替换固定前景

**Files:**
- No local file changes.

**Interfaces:**
- Consumes: Task 1 的 PNG。
- Produces: ChatCut 时间轴 `中欧三国风华13天_纪录片固定浮层版`。

- [ ] **Step 1: 上传并注册新图片资产**

使用 ChatCut 上传槽以 `image/png`、1080×1920 元数据注册图片，确认媒体池中出现 v7 资产。

- [ ] **Step 2: 复制当前 98px 字幕时间轴**

复制 `中欧三国风华13天_金色均匀98字幕版`，新版本保留 V1 背景、A1 音频、字幕配置和 1328 帧时长。

- [ ] **Step 3: 原位替换 V2 图片**

删除复制时间轴 V2 中现有图片，以新图片资产添加 0–1328 帧、1080×1920、left=0、top=0 的固定前景。

### Task 3: 视觉验证、导出与交付

**Files:**
- Create: `C:/Users/49167/Documents/视频号剪辑/travel-poster-video/central-europe-13d/v7-documentary-preview/`
- Create: `D:/AI生成文件/欧洲视频/中欧三国风华13天_纪录片固定浮层版_20260720.mp4`

**Interfaces:**
- Consumes: Task 2 的 ChatCut 时间轴。
- Produces: 已验证并自动打开的最终 MP4。

- [ ] **Step 1: 抽帧验证**

检查至少 frame 300、600、900、1200，确认背景可见、无黄色大底、四组文案固定、无文字截断，98px 字幕只显示一行且不遮挡最后一组卖点。

- [ ] **Step 2: 导出视频**

ChatCut 导出设置：1080p、H.264、30fps，文件名 `中欧三国风华13天_纪录片固定浮层版.mp4`。

- [ ] **Step 3: 校验规格**

Run:

```powershell
ffprobe -v error -show_entries stream=codec_name,codec_type,width,height,r_frame_rate -show_entries format=duration,size -of json "D:\AI生成文件\欧洲视频\中欧三国风华13天_纪录片固定浮层版_20260720.mp4"
```

Expected: H.264/AAC、1080×1920、30fps、时长约 44.35 秒。

- [ ] **Step 4: 自动打开成片**

Run:

```powershell
Start-Process -FilePath "D:\AI生成文件\欧洲视频\中欧三国风华13天_纪录片固定浮层版_20260720.mp4"
```
