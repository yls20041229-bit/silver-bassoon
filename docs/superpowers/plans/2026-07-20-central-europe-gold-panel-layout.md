# 中欧三国风华金色区域排版优化 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在保留现有视频、配音和98号单行字幕的前提下，优化金色信息区并把顶部团期缩减为9月22日与10月11日。

**Architecture:** 继续使用现有 Pillow 前景图生成器，只调整团期绘制和金色区域绘制函数。生成新的1080×1920透明PNG后，复制当前 ChatCut 时间线并原位替换最上层前景图，避免影响历史版本。

**Tech Stack:** Python 3、Pillow、ChatCut 可编辑时间线、ChatCut 云端画面验证。

## Global Constraints

- 画布固定为1080×1920。
- 背景视频、配音、44.352秒时长与98号单行字幕保持不变。
- 顶部只显示“9月22日｜10月11日”，不得出现7月或8月。
- 原“金色均匀98字幕版”时间线必须保留。
- 金色区域使用四段纵向结构，不使用三列表格或竖向分隔线。

---

### Task 1: 更新透明前景图生成器

**Files:**
- Modify: `C:/Users/49167/Documents/视频号剪辑/travel-poster-video/central-europe-13d/build_overlay_reference_style.py`
- Create: `C:/Users/49167/Documents/视频号剪辑/travel-poster-video/central-europe-13d/中欧三国风华_参考片同款前景_v9_金色舒展排版版.png`

**Interfaces:**
- Consumes: 现有 `build_overlay()`、字体辅助函数和产品文案。
- Produces: 1080×1920 RGBA PNG，可直接作为 ChatCut V2 全时长前景图。

- [ ] **Step 1: 修改团期绘制**

将原7月、8月、9月、10月两行团期替换为仅含9月与10月的一行：

```python
draw.text(
    (64, 584),
    "出发团期：9月22日｜10月11日",
    font=font(43, True),
    fill=RED,
    stroke_width=5,
    stroke_fill=WHITE,
)
```

- [ ] **Step 2: 增加纵向金色板块绘制函数**

```python
def gold_section(draw, y, title, line_1, line_2, show_divider=True):
    draw.text((28, y), title, font=font(42, True), fill=RED,
              stroke_width=4, stroke_fill=WHITE)
    draw.text((40, y + 54), line_1, font=fit_body_font(draw, line_1), fill=(38, 31, 24, 255))
    draw.text((40, y + 98), line_2, font=fit_body_font(draw, line_2), fill=(38, 31, 24, 255))
    if show_divider:
        draw.line((28, y + 148, 1052, y + 148), fill=(91, 62, 14, 150), width=2)
```

- [ ] **Step 3: 绘制连续金色半透明底与四段内容**

使用 y=1084 至1768的暖金色半透明底，四段起始位置为1112、1270、1428、1586；正文严格使用设计说明中的两行文案。

- [ ] **Step 4: 运行生成器并检查输出属性**

Run:

```powershell
python "C:\Users\49167\Documents\视频号剪辑\travel-poster-video\central-europe-13d\build_overlay_reference_style.py"
```

Expected: 输出PNG存在、尺寸1080×1920、RGBA模式，且文件名包含 `v9_金色舒展排版版`。

- [ ] **Step 5: 目视检查前景图**

使用本地图像查看确认：无乱码、无文字裁切、无7月或8月、四段间距一致、最后一段不进入字幕区域。

### Task 2: 替换到复制后的 ChatCut 时间线

**Files:**
- Input: `C:/Users/49167/Documents/视频号剪辑/travel-poster-video/central-europe-13d/中欧三国风华_参考片同款前景_v9_金色舒展排版版.png`
- Output: ChatCut 时间线 `中欧三国风华13天_金色舒展排版版`

**Interfaces:**
- Consumes: Task 1 PNG、时间线 `1932b2611b`。
- Produces: 新时间线上的全时长V2前景图，背景视频、音频和字幕继承原版本。

- [ ] **Step 1: 上传PNG并确认云端素材就绪**

使用 ChatCut `import_media` 会话及官方 `upload-media.mjs` 辅助脚本导入，记录返回的 `assetId`。

- [ ] **Step 2: 复制原时间线**

调用 `manage_timelines duplicate`，源为 `1932b2611b`，新名称为 `中欧三国风华13天_金色舒展排版版`，并激活新时间线。

- [ ] **Step 3: 原位替换V2前景图**

读取新时间线V2项目，使用一次原子 `edit_item` 操作删除旧图片并添加新图片：从第0帧开始、持续1328帧、1080×1920、位置(0,0)、不透明度1。

- [ ] **Step 4: 结构验证**

读取V2确认只有一个图片项目，范围为0至1327帧；读取字幕确认98号、单行设置仍存在。

### Task 3: 合成画面验证与交付

**Files:**
- Create: `C:/Users/49167/Documents/视频号剪辑/travel-poster-video/central-europe-13d/v9-gold-layout-preview/frame-300.jpg`
- Create: `C:/Users/49167/Documents/视频号剪辑/travel-poster-video/central-europe-13d/v9-gold-layout-preview/frame-900.jpg`

**Interfaces:**
- Consumes: Task 2 新时间线。
- Produces: 两张实际合成帧作为视觉验收证据。

- [ ] **Step 1: 渲染代表帧**

调用 `view_timeline_frames` 渲染第300帧和第900帧，并把返回图像保存到上述路径。

- [ ] **Step 2: 目视验收**

确认顶部仅出现9月22日与10月11日；金色区四段纵向排布清晰；背景视频仍可见；98号字幕与正文不重叠。

- [ ] **Step 3: 交付可编辑版本**

保持新时间线为激活状态，向用户报告完成情况并让其在 ChatCut 中直接预览。除非用户明确要求，不在此步骤自动导出MP4。

## Environment Note

当前工作目录不是Git仓库，因此本计划不包含提交或分支清理步骤；历史版本通过 ChatCut 时间线复制保留。
