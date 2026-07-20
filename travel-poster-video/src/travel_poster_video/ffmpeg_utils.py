"""FFmpeg 与 FFprobe 的安全调用封装。"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Sequence


def require_media_tools() -> None:
    missing = [name for name in ("ffmpeg", "ffprobe") if shutil.which(name) is None]
    if missing:
        raise FileNotFoundError(f"缺少媒体工具：{', '.join(missing)}。请安装 FFmpeg 并加入 PATH")


def run_media_command(command: Sequence[str], *, description: str) -> subprocess.CompletedProcess[str]:
    """运行命令并把冗长英文错误转换为带业务上下文的异常。"""

    result = subprocess.run(
        list(command),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        detail = result.stderr.strip()[-4000:]
        raise RuntimeError(f"{description}失败（退出码 {result.returncode}）：\n{detail}")
    return result


def probe_media(path: str | Path) -> dict:
    require_media_tools()
    result = run_media_command(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(Path(path).resolve()),
        ],
        description=f"读取媒体信息 {path}",
    )
    return json.loads(result.stdout)


def media_duration(path: str | Path) -> float:
    info = probe_media(path)
    try:
        duration = float(info["format"]["duration"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"无法读取视频时长：{path}") from exc
    if duration <= 0:
        raise ValueError(f"视频时长无效：{path}")
    return duration

