# 旅行镂空海报视频生成器（MVP）

输入一份中文行程和一个风景视频素材文件夹，自动生成固定前景、动态背景的
1080×1920 旅行短视频。程序不会保留或添加任何音频。

## 环境要求

- Windows 10/11
- Python 3.11 或更高版本
- FFmpeg 和 FFprobe 已加入 PATH
- OpenAI 或 DeepSeek API 密钥

## 安装

在项目目录打开 PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

编辑 `.env`。使用 OpenAI 时把 `LLM_BASE_URL` 留空；使用 DeepSeek 时参考：

```dotenv
LLM_API_KEY=你的密钥
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
```

## 一键生成

行程可以是 `.txt`、`.docx` 路径，也可以直接粘贴文本：

```powershell
.\.venv\Scripts\travel-poster-video.exe all `
  --itinerary "D:\行程\德国荷兰.docx" `
  --videos "D:\素材\德国荷兰" `
  --output-dir "D:\输出\德国荷兰成片"
```

输出目录包含：

- `itinerary.json`：模型提炼结果，可人工修改。
- `overlay.png`：带 Alpha 通道的固定透明海报。
- `overlay_preview.jpg`：海报叠加到第一段素材上的预览。
- `final_video.mp4`：完整竖屏视频，无音轨。

## 分步运行

```powershell
# 仅提炼行程
.\.venv\Scripts\travel-poster-video.exe extract --itinerary "行程.docx" --output "itinerary.json"

# 修改 JSON 后重新生成海报，不再调用模型
.\.venv\Scripts\travel-poster-video.exe poster --json "itinerary.json" --output "overlay.png"

# 使用现有海报重新合成视频
.\.venv\Scripts\travel-poster-video.exe render --videos "D:\素材" --overlay "overlay.png" --output "final.mp4"
```

素材按文件名自然排序，例如 `2.mp4` 会排在 `10.mp4` 前。每段素材完整使用，
最终时长为全部素材时长之和。所有素材会自动居中裁剪为 1080×1920、30 fps。

## 测试

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
