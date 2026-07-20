"""把多段风景素材拼接为背景，并全程叠加固定透明海报。"""

from __future__ import annotations

import re
import tempfile
from pathlib import Path

from PIL import Image

from .ffmpeg_utils import media_duration, require_media_tools, run_media_command


VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".m4v", ".webm"}


def natural_sort_key(value: str | Path) -> list[str | int]:
    """让 2.mp4 排在 10.mp4 前，同时忽略英文大小写。"""

    name = value.name if isinstance(value, Path) else str(value)
    return [int(part) if part.isdigit() else part.casefold() for part in re.split(r"(\d+)", name)]


def discover_videos(folder: str | Path) -> list[Path]:
    root = Path(folder).expanduser().resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"视频素材文件夹不存在：{root}")
    videos = [
        path
        for path in root.iterdir()
        if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS
    ]
    videos.sort(key=natural_sort_key)
    if not videos:
        raise ValueError(f"素材文件夹中没有支持的视频：{root}")
    return videos


def _validate_overlay(path: Path) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"透明海报不存在：{path}")
    with Image.open(path) as image:
        if image.size != (1080, 1920):
            raise ValueError(f"透明海报必须为 1080×1920，实际为 {image.width}×{image.height}")
        if image.mode != "RGBA":
            raise ValueError(f"透明海报必须包含 Alpha 通道（RGBA），实际模式为 {image.mode}")


def _normalize_clip(source: Path, target: Path, *, preset: str, crf: int) -> None:
    video_filter = (
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,setsar=1,fps=30"
    )
    run_media_command(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(source),
            "-map",
            "0:v:0",
            "-an",
            "-vf",
            video_filter,
            "-c:v",
            "libx264",
            "-preset",
            preset,
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-video_track_timescale",
            "90000",
            str(target),
        ],
        description=f"规范化素材 {source.name}",
    )


def _write_concat_list(paths: list[Path], target: Path) -> None:
    # 中间文件统一使用纯数字名称，因此不涉及单引号转义问题。
    lines = [f"file '{path.resolve().as_posix()}'" for path in paths]
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")


def render_video(
    videos_folder: str | Path,
    overlay_path: str | Path,
    output_path: str | Path,
    *,
    preset: str = "medium",
    crf: int = 20,
) -> Path:
    """完整拼接全部素材并叠加海报，输出无音轨竖屏 MP4。"""

    require_media_tools()
    clips = discover_videos(videos_folder)
    overlay = Path(overlay_path).expanduser().resolve()
    _validate_overlay(overlay)
    output = Path(output_path).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="travel-poster-", dir=output.parent) as temp_name:
        temp_dir = Path(temp_name)
        normalized: list[Path] = []
        for index, clip in enumerate(clips, start=1):
            target = temp_dir / f"clip-{index:04d}.mp4"
            _normalize_clip(clip, target, preset=preset, crf=crf)
            normalized.append(target)

        concat_list = temp_dir / "concat.txt"
        _write_concat_list(normalized, concat_list)
        base_video = temp_dir / "base.mp4"
        run_media_command(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_list),
                "-c",
                "copy",
                "-an",
                str(base_video),
            ],
            description="拼接背景视频",
        )

        duration = media_duration(base_video)
        filter_graph = (
            "[1:v]format=rgba[poster];"
            "[0:v][poster]overlay=0:0:format=auto,format=yuv420p[outv]"
        )
        run_media_command(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(base_video),
                "-loop",
                "1",
                "-framerate",
                "30",
                "-i",
                str(overlay),
                "-filter_complex",
                filter_graph,
                "-map",
                "[outv]",
                "-an",
                "-t",
                f"{duration:.6f}",
                "-r",
                "30",
                "-c:v",
                "libx264",
                "-preset",
                preset,
                "-crf",
                str(crf),
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(output),
            ],
            description="叠加透明海报",
        )

    return output
