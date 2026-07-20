from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from travel_poster_video.video_blender import (
    discover_videos,
    natural_sort_key,
    render_video,
)


pytestmark = pytest.mark.skipif(
    shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None,
    reason="FFmpeg/FFprobe 不可用",
)


def _make_video(path: Path, color: str, duration: float = 0.5) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c={color}:s=180x320:r=30:d={duration}",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(path),
        ],
        check=True,
    )


def _probe(path: Path) -> dict:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return json.loads(result.stdout)


def test_natural_sort_orders_numeric_names():
    names = ["10.mp4", "2.mp4", "片段1.mp4"]
    assert sorted(names, key=natural_sort_key) == ["2.mp4", "10.mp4", "片段1.mp4"]


def test_discover_videos_filters_and_sorts(tmp_path):
    for name in ("10.mp4", "2.mov", "说明.txt", "封面.png"):
        (tmp_path / name).touch()

    assert [path.name for path in discover_videos(tmp_path)] == ["2.mov", "10.mp4"]


def test_render_video_concatenates_without_audio_and_keeps_overlay(tmp_path):
    clips = tmp_path / "clips"
    clips.mkdir()
    _make_video(clips / "2.mp4", "blue")
    _make_video(clips / "10.mp4", "green")

    overlay = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle((0, 0, 120, 120), fill=(255, 0, 0, 255))
    overlay_path = tmp_path / "overlay.png"
    overlay.save(overlay_path)

    output = tmp_path / "final.mp4"
    render_video(clips, overlay_path, output, preset="ultrafast")

    info = _probe(output)
    streams = info["streams"]
    video_streams = [stream for stream in streams if stream["codec_type"] == "video"]
    audio_streams = [stream for stream in streams if stream["codec_type"] == "audio"]
    assert len(video_streams) == 1
    assert audio_streams == []
    assert video_streams[0]["width"] == 1080
    assert video_streams[0]["height"] == 1920
    assert abs(float(info["format"]["duration"]) - 1.0) <= 0.2

    first_frame = tmp_path / "first.png"
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(output),
            "-frames:v",
            "1",
            str(first_frame),
        ],
        check=True,
    )
    pixel = Image.open(first_frame).convert("RGB").getpixel((40, 40))
    assert pixel[0] > 180 and pixel[1] < 80 and pixel[2] < 80
