# Travel Poster Video MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 先交付一个能把中文行程与本地视频素材自动转换成固定镂空海报短视频的 MVP，再在 MVP 验收后扩展为长期使用的 Codex 技能。

**Architecture:** MVP 使用一个小型 Python 包实现三段确定的数据流：OpenAI 兼容模型提炼结构化 JSON、Pillow 生成 RGBA 海报、FFmpeg 规范化并拼接视频后叠加海报。完整版在不改变这些接口的前提下增加 Claude、YAML 模板、多套样式、Codex 技能和更完整的故障恢复。

**Tech Stack:** Python 3.11+、Pydantic 2、Pillow、python-docx、OpenAI Python SDK、FFmpeg/FFprobe、pytest

---

## 文件结构

```text
travel-poster-video/
├─ pyproject.toml                   # 包信息、依赖和命令行入口
├─ README.md                        # 中文安装与使用说明
├─ .env.example                     # API 配置示例
├─ src/travel_poster_video/
│  ├─ __init__.py                   # 版本信息
│  ├─ models.py                     # 行程 JSON 数据模型
│  ├─ document_reader.py            # 文本、TXT、DOCX 读取
│  ├─ itinerary_extractor.py        # 模型提示词、调用和校验
│  ├─ font_manager.py               # 中文字体查找
│  ├─ poster_generator.py           # RGBA 海报绘制
│  ├─ ffmpeg_utils.py               # FFmpeg/FFprobe 通用调用
│  ├─ video_blender.py              # 素材规范化、拼接和覆盖
│  └─ cli.py                        # extract/poster/render/all 命令
├─ tests/
│  ├─ test_models.py
│  ├─ test_document_reader.py
│  ├─ test_itinerary_extractor.py
│  ├─ test_poster_generator.py
│  └─ test_video_blender.py
└─ codex-skill/travel-poster-video/SKILL.md  # 完整版阶段增加
```

## 第一阶段：MVP

### Task 1: 项目骨架与行程数据模型

**Files:**
- Create: `travel-poster-video/pyproject.toml`
- Create: `travel-poster-video/src/travel_poster_video/__init__.py`
- Create: `travel-poster-video/src/travel_poster_video/models.py`
- Test: `travel-poster-video/tests/test_models.py`

- [ ] **Step 1: 写失败测试**

测试合法 JSON 能解析，缺少板块字段会失败，卖点不足三条会失败：

```python
def test_itinerary_requires_three_selling_points(valid_payload):
    valid_payload["left_selling_points"] = ["仅一条"]
    with pytest.raises(ValidationError):
        ItineraryData.model_validate(valid_payload)
```

- [ ] **Step 2: 运行测试并确认因模块不存在而失败**

Run: `python -m pytest tests/test_models.py -v`

Expected: FAIL，提示无法导入 `travel_poster_video.models`。

- [ ] **Step 3: 实现最小数据模型**

使用 `Section` 和 `ItineraryData` 两个 Pydantic 模型，字段与设计文档完全一致；`left_selling_points` 限定 3–5 条，所有文本去除首尾空格并拒绝空字符串。

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_models.py -v`

Expected: PASS。

### Task 2: 中文行程读取

**Files:**
- Create: `travel-poster-video/src/travel_poster_video/document_reader.py`
- Test: `travel-poster-video/tests/test_document_reader.py`

- [ ] **Step 1: 写 TXT、DOCX 与直接文本的失败测试**

```python
def test_read_direct_text():
    assert read_itinerary("第一天 北京出发") == "第一天 北京出发"

def test_read_utf8_txt(tmp_path):
    path = tmp_path / "行程.txt"
    path.write_text("德国十三天", encoding="utf-8")
    assert read_itinerary(path) == "德国十三天"
```

DOCX 测试同时写入段落和表格，断言两者都被读取。

- [ ] **Step 2: 运行测试确认失败原因正确**

Run: `python -m pytest tests/test_document_reader.py -v`

Expected: FAIL，模块不存在。

- [ ] **Step 3: 实现读取器**

直接文本原样返回；路径存在时按扩展名处理。TXT 依次尝试 UTF-8-SIG、UTF-8、GB18030；DOCX 合并非空段落与表格单元格；DOC 和其他扩展名抛出带中文说明的 `ValueError`。

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_document_reader.py -v`

Expected: PASS。

### Task 3: OpenAI 兼容模型提炼

**Files:**
- Create: `travel-poster-video/src/travel_poster_video/itinerary_extractor.py`
- Test: `travel-poster-video/tests/test_itinerary_extractor.py`

- [ ] **Step 1: 写 JSON 清理与依赖注入失败测试**

```python
def test_extracts_json_from_markdown_fence(fake_client, valid_payload):
    fake_client.response = "```json\n" + json.dumps(valid_payload, ensure_ascii=False) + "\n```"
    result = extract_itinerary("行程正文", client=fake_client)
    assert result.top_title == valid_payload["top_title"]
```

增加非法 JSON 与字段缺失的重试测试，断言最多调用三次后抛出清晰异常。

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_itinerary_extractor.py -v`

Expected: FAIL，提炼器不存在。

- [ ] **Step 3: 实现提炼器**

实现固定中文系统提示词，要求只输出 JSON、禁止编造、限制文案长度。客户端接口只要求实现 `complete(system_prompt, user_prompt) -> str`，生产客户端使用 OpenAI SDK，并从 `LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL` 读取配置，因此同一实现兼容 OpenAI 和 DeepSeek。

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_itinerary_extractor.py -v`

Expected: PASS，且测试不访问网络。

### Task 4: 中文透明海报

**Files:**
- Create: `travel-poster-video/src/travel_poster_video/font_manager.py`
- Create: `travel-poster-video/src/travel_poster_video/poster_generator.py`
- Test: `travel-poster-video/tests/test_poster_generator.py`

- [ ] **Step 1: 写像素级失败测试**

测试输出为 1080×1920 RGBA；中部中心点 Alpha 为 0；顶部与底部 Alpha 非 0；金色分割线存在；中文渲染区域包含非背景像素。

```python
def test_overlay_has_transparent_window(valid_itinerary, tmp_path, chinese_font):
    output = tmp_path / "overlay.png"
    generate_overlay(valid_itinerary, output, font_path=chinese_font)
    image = Image.open(output)
    assert image.mode == "RGBA"
    assert image.size == (1080, 1920)
    assert image.getpixel((900, 900))[3] == 0
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_poster_generator.py -v`

Expected: FAIL，生成器不存在。

- [ ] **Step 3: 实现字体查找、换行与绘制**

字体优先使用显式路径，再搜索微软雅黑、黑体和思源黑体。提供按像素宽度换行、居中文字和从最大字号向下适配的辅助函数。顶部 0–400 使用黑色 Alpha 179；中部保持透明，仅绘制左侧卖点；底部 1400–1920 使用样片风格的金黄色 Alpha 190，并绘制三个红色板块标题、深色详情和 CTA。

- [ ] **Step 4: 运行测试确认通过并生成预览**

Run: `python -m pytest tests/test_poster_generator.py -v`

Expected: PASS，并人工查看测试产物确认中文没有乱码。

### Task 5: FFmpeg 视频拼接与固定覆盖

**Files:**
- Create: `travel-poster-video/src/travel_poster_video/ffmpeg_utils.py`
- Create: `travel-poster-video/src/travel_poster_video/video_blender.py`
- Test: `travel-poster-video/tests/test_video_blender.py`

- [ ] **Step 1: 写自然排序和端到端失败测试**

使用 FFmpeg 生成两段不同颜色、各 0.5 秒的测试视频，以 `2.mp4` 和 `10.mp4` 命名；生成简单透明覆盖图；渲染后通过 FFprobe 断言：1080×1920、约 1 秒、只有一个视频流且没有音频流。

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_video_blender.py -v`

Expected: FAIL，视频模块不存在。

- [ ] **Step 3: 实现视频流水线**

检查 FFmpeg/FFprobe；自然排序发现素材；逐段缩放、居中裁剪、统一为 1080×1920、30 fps、H.264/yuv420p 且去音频；使用 concat demuxer 无缝拼接规范化片段；使用 `overlay` 滤镜让 PNG 覆盖完整时间轴；最终使用 `+faststart` 输出无音轨 MP4。

- [ ] **Step 4: 运行端到端测试确认通过**

Run: `python -m pytest tests/test_video_blender.py -v`

Expected: PASS。

### Task 6: 一键命令、说明与 MVP 实片验证

**Files:**
- Create: `travel-poster-video/src/travel_poster_video/cli.py`
- Create: `travel-poster-video/.env.example`
- Create: `travel-poster-video/README.md`
- Test: update all test files as needed

- [ ] **Step 1: 写 CLI 参数解析失败测试**

断言 `all` 命令必须接收行程、素材目录和输出目录；`poster` 可从人工修改过的 JSON 重新生成海报；`render` 可跳过模型直接使用现有海报。

- [ ] **Step 2: 运行 CLI 测试确认失败**

Run: `python -m pytest -v`

Expected: FAIL，入口不存在。

- [ ] **Step 3: 实现四个命令**

提供 `extract`、`poster`、`render`、`all`。`all` 依次生成 `itinerary.json`、`overlay.png`、`overlay_preview.jpg` 和 `final_video.mp4`。每一步打印简短中文进度与绝对输出路径。

- [ ] **Step 4: 完整测试与静态编译检查**

Run: `python -m pytest -v`

Expected: 全部 PASS。

Run: `python -m compileall -q src`

Expected: exit code 0。

- [ ] **Step 5: 使用真实素材做 MVP 验证**

在用户提供模型密钥和一份行程后执行完整 `all` 命令。若暂未提供密钥，使用经用户确认或样片提取的 JSON 跳过模型，仅验证海报与视频渲染。输出检查：1080×1920、无音轨、时长等于素材总时长、首尾帧均含固定前景。

## 第二阶段：完整版（MVP 验收后）

### Task 7: 多模型与可配置模板

**Files:**
- Create: `travel-poster-video/src/travel_poster_video/llm_clients.py`
- Create: `travel-poster-video/src/travel_poster_video/config.py`
- Create: `travel-poster-video/config.example.yaml`
- Modify: `itinerary_extractor.py`, `poster_generator.py`, `cli.py`
- Test: `tests/test_llm_clients.py`, `tests/test_config.py`

- [ ] 增加 Anthropic Claude 客户端，并保留 OpenAI/DeepSeek 兼容客户端。
- [ ] 把颜色、区域、字号、透明度、CTA 和编码参数移入 YAML。
- [ ] 为配置默认值、非法颜色、非法区域和三种客户端响应写失败测试后实现。

### Task 8: 可靠性、预览与恢复

**Files:**
- Modify: `poster_generator.py`, `video_blender.py`, `cli.py`
- Test: update poster and video tests

- [ ] 增加文案溢出诊断、带背景的海报预览、损坏素材显式跳过选项、输出备份、失败日志和临时目录恢复。
- [ ] 增加首帧、中央帧、末帧截图验证，确保固定前景没有漂移。

### Task 9: Codex 长期使用技能

**Files:**
- Create: `travel-poster-video/codex-skill/travel-poster-video/SKILL.md`
- Create: `travel-poster-video/codex-skill/travel-poster-video/scripts/run.ps1`
- Modify: `README.md`

- [ ] 使用 skill-creator 工作流创建并验证技能。
- [ ] 技能只负责编排和输入检查，所有业务处理调用 Python CLI。
- [ ] 用自然语言指令完成一次真实端到端运行，并记录安装与升级方式。

## 验收门槛

MVP 只有同时满足以下条件才进入完整版开发：

- 所有 pytest 测试通过。
- 真实素材输出为 1080×1920 H.264 MP4。
- 输出无音频流。
- 最终时长与全部素材时长之和误差不超过 0.2 秒。
- 前景在首帧、中间帧和末帧位置完全一致。
- 中部透明区域能看到背景视频。
- 中文无乱码，海报文字没有越界或被裁切。

