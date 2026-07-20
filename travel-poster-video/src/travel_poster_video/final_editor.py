"""Final 28-second vertical edit assembly for the Italy/Sicily promo."""

from __future__ import annotations

import json
import math
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from PIL import Image, ImageDraw, ImageFont

from .ffmpeg_utils import probe_media, require_media_tools, run_media_command


CANVAS_SIZE = (1080, 1920)


@dataclass(frozen=True, slots=True)
class TimelineShot:
    shot_name: str
    duration: float
    text: str
    candidate_index: int = 1
    highlight: str = ""
    secondary_text: str = ""
    text_y: int = 280
    font_size: int = 86


@dataclass(frozen=True, slots=True)
class FinalEditResult:
    output_file: Path
    working_dir: Path
    timeline_json: Path
    segments_dir: Path


DEFAULT_TIMELINE: tuple[TimelineShot, ...] = (
    TimelineShot("shot_01", 2.0, "普通意大利团看腻了？", text_y=1040, font_size=78),
    TimelineShot("shot_02a", 0.5, "罗马", font_size=110),
    TimelineShot("shot_02b", 0.5, "佛罗伦萨", font_size=100),
    TimelineShot("shot_02c", 0.5, "威尼斯", font_size=110),
    TimelineShot("shot_02d", 0.5, "米兰", font_size=110),
    TimelineShot("shot_03", 2.0, "这条16天不一样", font_size=82),
    TimelineShot("shot_04", 2.0, "多了西西里环岛", highlight="西西里环岛", font_size=86),
    TimelineShot("shot_05", 2.0, "欧洲活火山：埃特纳", candidate_index=3, highlight="埃特纳", font_size=78),
    TimelineShot("shot_06", 2.0, "白色悬崖：土耳其阶梯", highlight="土耳其阶梯", font_size=72),
    TimelineShot("shot_07", 2.0, "悬崖小镇：陶尔米纳", font_size=74),
    TimelineShot("shot_08", 2.0, "电影感小城：锡拉库萨", font_size=72),
    TimelineShot("shot_09", 2.0, "阿马尔菲海岸", font_size=88),
    TimelineShot("shot_10", 2.0, "五渔村：彩色悬崖小镇", font_size=72),
    TimelineShot("shot_11", 2.0, "多洛米蒂刀锋山", highlight="多洛米蒂", font_size=86),
    TimelineShot("shot_12", 3.0, "不想只打卡，想深度玩", text_y=1020, font_size=74),
    TimelineShot(
        "shot_13",
        3.0,
        "评论：意大利16",
        highlight="评论：意大利16",
        secondary_text="9月16日出发｜意大利+西西里16日",
        text_y=760,
        font_size=92,
    ),
)


def timeline_duration(timeline: Sequence[TimelineShot]) -> float:
    return round(sum(item.duration for item in timeline), 3)


def build_audio_filter(*, source_duration: float, target_duration: float) -> str:
    if source_duration <= 0 or target_duration <= 0:
        raise ValueError("音频时长必须大于 0")
    if source_duration > target_duration:
        speed = source_duration / target_duration
        filters = [f"atrim=0:{source_duration:.6f}", "asetpts=PTS-STARTPTS"]
        filters.extend(_atempo_chain(speed))
        return ",".join(filters)
    pad = target_duration - source_duration
    return f"atrim=0:{source_duration:.6f},asetpts=PTS-STARTPTS,apad=pad_dur={pad:.6f}"


def render_overlay_image(shot: TimelineShot, output: str | Path) -> Path:
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGBA", CANVAS_SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    font = _load_font(shot.font_size)
    secondary_font = _load_font(38)

    lines = _wrap_text(shot.text, font, max_width=920)
    line_height = int(shot.font_size * 1.18)
    start_y = shot.text_y
    for offset, line in enumerate(lines):
        _draw_centered_rich_text(
            draw,
            line,
            font,
            y=start_y + offset * line_height,
            highlight=shot.highlight,
        )

    if shot.secondary_text:
        _draw_centered_text(
            draw,
            shot.secondary_text,
            secondary_font,
            y=start_y + len(lines) * line_height + 34,
            fill=(255, 255, 255, 230),
            stroke_width=3,
        )

    image.save(path)
    return path


def render_final_edit(
    *,
    candidates_dir: str | Path,
    voiceover_file: str | Path,
    output_file: str | Path,
    working_dir: str | Path,
    timeline: Sequence[TimelineShot] = DEFAULT_TIMELINE,
    preset: str = "veryfast",
    crf: int = 20,
) -> FinalEditResult:
    require_media_tools()
    total_duration = timeline_duration(timeline)
    if total_duration != 28.0:
        raise ValueError(f"时间轴必须为 28 秒，当前为 {total_duration}")

    candidates = Path(candidates_dir).expanduser().resolve()
    voiceover = Path(voiceover_file).expanduser().resolve()
    output = Path(output_file).expanduser().resolve()
    work = Path(working_dir).expanduser().resolve()
    overlays = work / "overlays"
    segments = work / "segments"
    for directory in (work, overlays, segments, output.parent):
        directory.mkdir(parents=True, exist_ok=True)

    segment_paths: list[Path] = []
    cursor = 0.0
    timeline_payload: list[dict] = []
    for index, shot in enumerate(timeline, start=1):
        clip = candidates / f"{shot.shot_name}_candidate_{shot.candidate_index:02d}.mp4"
        if not clip.is_file():
            raise FileNotFoundError(f"候选片段不存在：{clip}")
        overlay = render_overlay_image(shot, overlays / f"{index:02d}_{shot.shot_name}.png")
        segment = segments / f"{index:02d}_{shot.shot_name}.mp4"
        _render_segment(
            clip=clip,
            overlay=overlay,
            output=segment,
            duration=shot.duration,
            preset=preset,
            crf=crf,
        )
        segment_paths.append(segment)
        timeline_payload.append(
            {
                "shot_name": shot.shot_name,
                "candidate": clip.name,
                "start": round(cursor, 3),
                "duration": shot.duration,
                "text": shot.text,
            }
        )
        cursor += shot.duration

    concat_list = work / "concat.txt"
    _write_concat_list(segment_paths, concat_list)
    video_only = work / "final_video_only.mp4"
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
            str(video_only),
        ],
        description="拼接最终画面",
    )

    voice_duration = _audio_duration(voiceover)
    audio_filter = build_audio_filter(source_duration=voice_duration, target_duration=total_duration)
    run_media_command(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(video_only),
            "-i",
            str(voiceover),
            "-filter_complex",
            (
                f"[0:v]trim=0:{total_duration:.3f},setpts=PTS-STARTPTS,"
                "fps=30,format=yuv420p[v];"
                f"[1:a]{audio_filter},loudnorm=I=-16:TP=-1.5:LRA=11[a]"
            ),
            "-map",
            "[v]",
            "-map",
            "[a]",
            "-t",
            f"{total_duration:.3f}",
            "-c:v",
            "libx264",
            "-preset",
            preset,
            "-crf",
            str(crf),
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(output),
        ],
        description="合成口播音频",
    )

    timeline_json = work / "final_timeline.json"
    timeline_json.write_text(json.dumps(timeline_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return FinalEditResult(output, work, timeline_json, segments)


def copy_final_to_folder(output_file: str | Path, folder: str | Path) -> Path:
    source = Path(output_file).expanduser().resolve()
    target_dir = Path(folder).expanduser().resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / source.name
    shutil.copyfile(source, target)
    return target


def _render_segment(
    *,
    clip: Path,
    overlay: Path,
    output: Path,
    duration: float,
    preset: str,
    crf: int,
) -> None:
    run_media_command(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(clip),
            "-loop",
            "1",
            "-t",
            f"{duration:.3f}",
            "-i",
            str(overlay),
            "-filter_complex",
            (
                f"[0:v]trim=0:{duration:.3f},setpts=PTS-STARTPTS,"
                "scale=1080:1920:force_original_aspect_ratio=increase,"
                "crop=1080:1920,setsar=1,fps=30[base];"
                "[1:v]format=rgba[ov];"
                "[base][ov]overlay=0:0:format=auto,format=yuv420p[outv]"
            ),
            "-map",
            "[outv]",
            "-an",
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
            str(output),
        ],
        description=f"渲染分镜 {output.name}",
    )


def _write_concat_list(paths: Sequence[Path], output: Path) -> None:
    lines = [f"file '{path.resolve().as_posix()}'" for path in paths]
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _audio_duration(path: Path) -> float:
    info = probe_media(path)
    audio_stream = next(
        (stream for stream in info.get("streams", []) if stream.get("codec_type") == "audio"),
        None,
    )
    if not audio_stream:
        raise ValueError(f"口播文件没有音频流：{path}")
    return float(audio_stream.get("duration") or info.get("format", {}).get("duration"))


def _atempo_chain(speed: float) -> list[str]:
    factors: list[float] = []
    remaining = speed
    while remaining > 2.0:
        factors.append(2.0)
        remaining /= 2.0
    while remaining < 0.5:
        factors.append(0.5)
        remaining /= 0.5
    factors.append(remaining)
    return [f"atempo={factor:.6f}" for factor in factors]


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    for font_path in (
        Path("C:/Windows/Fonts/msyhbd.ttc"),
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("C:/Windows/Fonts/simhei.ttf"),
    ):
        if font_path.is_file():
            return ImageFont.truetype(str(font_path), size=size)
    return ImageFont.truetype("arial.ttf", size=size)


def _wrap_text(text: str, font: ImageFont.FreeTypeFont, *, max_width: int) -> list[str]:
    if _text_width(text, font) <= max_width:
        return [text]
    lines: list[str] = []
    current = ""
    for char in text:
        trial = current + char
        if current and _text_width(trial, font) > max_width:
            lines.append(current)
            current = char
        else:
            current = trial
    if current:
        lines.append(current)
    return lines[:2]


def _draw_centered_rich_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    *,
    y: int,
    highlight: str,
) -> None:
    if highlight and highlight in text:
        before, rest = text.split(highlight, 1)
        after = rest
        parts = [
            (before, (255, 255, 255, 255)),
            (highlight, (255, 218, 68, 255)),
            (after, (255, 255, 255, 255)),
        ]
        total_width = sum(_text_width(part, font) for part, _ in parts if part)
        x = (CANVAS_SIZE[0] - total_width) // 2
        for part, fill in parts:
            if not part:
                continue
            draw.text(
                (x, y),
                part,
                font=font,
                fill=fill,
                stroke_width=5,
                stroke_fill=(0, 0, 0, 230),
            )
            x += _text_width(part, font)
        return

    _draw_centered_text(
        draw,
        text,
        font,
        y=y,
        fill=(255, 255, 255, 255),
        stroke_width=5,
    )


def _draw_centered_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    *,
    y: int,
    fill: tuple[int, int, int, int],
    stroke_width: int,
) -> None:
    width = _text_width(text, font)
    x = (CANVAS_SIZE[0] - width) // 2
    draw.text(
        (x, y),
        text,
        font=font,
        fill=fill,
        stroke_width=stroke_width,
        stroke_fill=(0, 0, 0, 230),
    )


def _text_width(text: str, font: ImageFont.FreeTypeFont) -> int:
    if not text:
        return 0
    bbox = font.getbbox(text)
    return bbox[2] - bbox[0]
