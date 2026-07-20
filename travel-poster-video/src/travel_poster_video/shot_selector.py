"""Local shot candidate selector for short-form travel videos."""

from __future__ import annotations

import csv
import json
import math
import re
import shutil
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Sequence

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageStat

from .ffmpeg_utils import probe_media, require_media_tools, run_media_command
from .video_blender import natural_sort_key


VIDEO_EXTENSIONS = {".mp4", ".mov"}


@dataclass(slots=True)
class ShotSpec:
    name: str
    duration: float = 3.0
    visual: str = ""
    screen_text: str = ""
    narration: str = ""
    edit_note: str = ""
    asset_keywords: list[str] = field(default_factory=list)
    time_range: str = ""


@dataclass(frozen=True, slots=True)
class VideoMetadata:
    path: Path
    duration: float
    width: int
    height: int
    fps: float


@dataclass(frozen=True, slots=True)
class ImageQuality:
    total: float
    sharpness: float
    brightness: float
    brightness_score: float
    vertical_score: float
    black_border_ratio: float
    blur_penalty: float
    reason: str


@dataclass(frozen=True, slots=True)
class FrameAnalysis:
    source_file: Path
    thumbnail_file: Path
    time: float
    quality_score: float
    reason: str


@dataclass(frozen=True, slots=True)
class Candidate:
    shot_name: str
    source_file: Path
    start_time: float
    end_time: float
    score: float
    reason: str
    output_file: Path | None = None
    thumbnail_file: Path | None = None
    quality_score: float = 0.0
    match_score: float = 0.0


@dataclass(frozen=True, slots=True)
class SelectionResult:
    output_dir: Path
    thumbnails_dir: Path
    candidates_dir: Path
    preview_frames_dir: Path
    contact_sheet: Path
    candidates_csv: Path
    shot_list_csv: Path
    missing_assets_report: Path
    metadata_json: Path
    total_candidates: int


SHOT_ALIASES: dict[str, list[str]] = {
    "shot_01": ["口播", "真人", "talking head", "host"],
    "shot_02a": ["罗马", "斗兽场", "rome", "colosseum"],
    "shot_02b": ["佛罗伦萨", "翡冷翠", "florence", "duomo", "圣母百花"],
    "shot_02c": ["威尼斯", "贡多拉", "venice", "gondola", "canal"],
    "shot_02d": ["米兰", "米兰大教堂", "milan", "milano", "duomo"],
    "shot_03": ["西西里地图", "意大利地图", "地图", "路线", "西西里航拍"],
    "shot_04": ["西西里环岛", "西西里航拍", "西西里南意", "西西里", "sicily"],
    "shot_05": ["埃特纳", "埃特纳火山", "火山", "etna", "volcano"],
    "shot_06": ["土耳其阶梯", "scala dei turchi", "turkish steps", "白色悬崖"],
    "shot_07": ["陶尔米纳", "taormina", "古希腊", "古剧场", "剧场", "希腊"],
    "shot_08": ["锡拉库萨", "奥提伽", "奥尔迪迦", "siracusa", "syracuse", "ortigia"],
    "shot_09": ["阿马尔菲", "波西塔诺", "amalfi", "positano"],
    "shot_10": ["五渔村", "马纳罗拉", "cinque terre", "manarola"],
    "shot_11": ["多洛米蒂", "刀锋山", "dolomites", "seceda", "富内斯", "孤独教堂"],
    "shot_12": ["口播", "真人", "西西里", "阿马尔菲", "多洛米蒂", "蒙太奇"],
    "shot_13": ["产品海报", "行程封面", "意大利地图", "西西里地图", "路线图", "地图"],
}


def parse_shot_specs(text: str) -> list[ShotSpec]:
    shots: list[ShotSpec] = []
    current: ShotSpec | None = None
    reading_keywords = False

    def flush() -> None:
        if current is not None:
            shots.append(current)

    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped:
            continue

        shot_match = re.match(r"^(shot_[\w]+):\s*$", stripped)
        if shot_match:
            flush()
            current = ShotSpec(name=shot_match.group(1))
            reading_keywords = False
            continue

        if current is None:
            continue

        if reading_keywords and stripped.startswith("- "):
            keyword = stripped[2:].strip()
            if keyword:
                current.asset_keywords.append(keyword)
            continue

        reading_keywords = False
        if ":" not in stripped:
            continue
        key, value = stripped.split(":", 1)
        key = key.strip()
        value = value.strip()
        if key == "asset_keywords":
            reading_keywords = True
        elif key == "time":
            current.time_range = value
        elif key == "duration":
            try:
                current.duration = float(value)
            except ValueError:
                current.duration = 3.0
        elif key == "visual":
            current.visual = value
        elif key == "screen_text":
            current.screen_text = value
        elif key == "narration":
            current.narration = value
        elif key == "edit_note":
            current.edit_note = value

    flush()
    return shots


def discover_source_videos(
    video_dirs: Sequence[str | Path] | None,
    source_files: Sequence[str | Path] | None,
) -> list[Path]:
    videos: list[Path] = []
    seen: set[Path] = set()

    def add(path: Path) -> None:
        resolved = path.expanduser().resolve()
        if resolved.suffix.lower() not in VIDEO_EXTENSIONS:
            return
        if resolved not in seen:
            videos.append(resolved)
            seen.add(resolved)

    for value in source_files or []:
        path = Path(value)
        if not path.is_file():
            raise FileNotFoundError(f"视频文件不存在：{path}")
        add(path)

    for value in video_dirs or []:
        root = Path(value).expanduser()
        if not root.is_dir():
            continue
        discovered = [
            path
            for path in root.rglob("*")
            if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS
        ]
        discovered.sort(key=natural_sort_key)
        for path in discovered:
            add(path)

    if not videos:
        raise ValueError("没有找到可用的 mp4/mov 视频素材")
    return videos


def probe_video_metadata(path: str | Path) -> VideoMetadata:
    media_path = Path(path).expanduser().resolve()
    info = probe_media(media_path)
    video_stream = next(
        (stream for stream in info.get("streams", []) if stream.get("codec_type") == "video"),
        None,
    )
    if not video_stream:
        raise ValueError(f"未找到视频流：{media_path}")

    duration_value = video_stream.get("duration") or info.get("format", {}).get("duration") or 0
    duration = float(duration_value)
    if duration <= 0:
        raise ValueError(f"视频时长无效：{media_path}")

    fps = _parse_fraction(video_stream.get("avg_frame_rate") or video_stream.get("r_frame_rate") or "30/1")
    return VideoMetadata(
        path=media_path,
        duration=duration,
        width=int(video_stream["width"]),
        height=int(video_stream["height"]),
        fps=fps,
    )


def _parse_fraction(value: str) -> float:
    if "/" in value:
        numerator, denominator = value.split("/", 1)
        denominator_float = float(denominator)
        if denominator_float == 0:
            return 0.0
        return float(numerator) / denominator_float
    return float(value)


def score_image(path: str | Path) -> ImageQuality:
    with Image.open(path) as image:
        rgb = image.convert("RGB")
        width, height = rgb.size
        gray = rgb.convert("L")
        gray.thumbnail((240, 240), Image.Resampling.LANCZOS)

        stat = ImageStat.Stat(gray)
        brightness = float(stat.mean[0])
        brightness_score = max(0.0, 100.0 - abs(brightness - 135.0) / 135.0 * 100.0)

        sharpness = _laplacian_sharpness(gray)
        blur_penalty = max(0.0, 60.0 - sharpness)

        vertical_score = _vertical_crop_score(width, height)
        black_border_ratio = _black_border_ratio(rgb)

        total = (
            sharpness * 0.38
            + brightness_score * 0.22
            + vertical_score * 100.0 * 0.20
            + (1.0 - black_border_ratio) * 100.0 * 0.15
            + (100.0 - blur_penalty) * 0.05
        )
        total = max(0.0, min(100.0, total))
        reason = (
            f"清晰度{sharpness:.1f}; 亮度{brightness:.1f}; "
            f"竖屏适配{vertical_score:.2f}; 黑边{black_border_ratio:.2f}"
        )
        return ImageQuality(
            total=total,
            sharpness=sharpness,
            brightness=brightness,
            brightness_score=brightness_score,
            vertical_score=vertical_score,
            black_border_ratio=black_border_ratio,
            blur_penalty=blur_penalty,
            reason=reason,
        )


def _vertical_crop_score(width: int, height: int) -> float:
    if width <= 0 or height <= 0:
        return 0.0
    aspect = height / width
    if aspect >= 1.55:
        return 1.0
    if aspect >= 1.0:
        return 0.86
    landscape_ratio = width / height
    if landscape_ratio <= 1.45:
        return 0.76
    if landscape_ratio <= 1.9:
        return 0.62
    return 0.48


def _laplacian_sharpness(gray: Image.Image) -> float:
    width, height = gray.size
    if width < 3 or height < 3:
        return 0.0
    values = list(gray.getdata())
    laplacian_values: list[int] = []
    for y in range(1, height - 1):
        row = y * width
        for x in range(1, width - 1):
            index = row + x
            value = (
                4 * values[index]
                - values[index - 1]
                - values[index + 1]
                - values[index - width]
                - values[index + width]
            )
            laplacian_values.append(value)
    mean = sum(laplacian_values) / len(laplacian_values)
    variance = sum((value - mean) ** 2 for value in laplacian_values) / len(laplacian_values)
    return min(100.0, math.sqrt(variance) * 0.9)


def _black_border_ratio(image: Image.Image) -> float:
    width, height = image.size
    if width <= 0 or height <= 0:
        return 1.0
    band_x = max(1, int(width * 0.08))
    band_y = max(1, int(height * 0.08))
    gray = image.convert("L")
    border_pixels: list[int] = []
    border_pixels.extend(gray.crop((0, 0, width, band_y)).getdata())
    border_pixels.extend(gray.crop((0, height - band_y, width, height)).getdata())
    border_pixels.extend(gray.crop((0, 0, band_x, height)).getdata())
    border_pixels.extend(gray.crop((width - band_x, 0, width, height)).getdata())
    if not border_pixels:
        return 0.0
    black = sum(1 for value in border_pixels if value < 18)
    return black / len(border_pixels)


def extract_and_score_thumbnails(
    metadata: VideoMetadata,
    thumbnails_root: Path,
    *,
    sample_every: float = 1.0,
) -> list[FrameAnalysis]:
    target_dir = thumbnails_root / _safe_stem(metadata.path)
    target_dir.mkdir(parents=True, exist_ok=True)
    for old_file in target_dir.glob("thumb_*.jpg"):
        old_file.unlink()

    fps_value = 1.0 / sample_every
    pattern = target_dir / "thumb_%05d.jpg"
    run_media_command(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(metadata.path),
            "-vf",
            f"fps={fps_value:.6f},scale=360:-2",
            "-q:v",
            "3",
            str(pattern),
        ],
        description=f"抽取缩略图 {metadata.path.name}",
    )

    analyses: list[FrameAnalysis] = []
    for index, thumbnail in enumerate(sorted(target_dir.glob("thumb_*.jpg")), start=0):
        time = index * sample_every
        if time > metadata.duration:
            continue
        quality = score_image(thumbnail)
        analyses.append(
            FrameAnalysis(
                source_file=metadata.path,
                thumbnail_file=thumbnail,
                time=time,
                quality_score=quality.total,
                reason=quality.reason,
            )
        )
    return analyses


def select_candidates_for_shot(
    shot: ShotSpec,
    frames: Sequence[FrameAnalysis],
    videos: dict[Path, VideoMetadata],
    *,
    clip_seconds: float = 3.0,
    per_shot: int = 3,
) -> list[Candidate]:
    ranked: list[Candidate] = []
    for frame in frames:
        metadata = videos.get(frame.source_file)
        if metadata is None or metadata.duration <= 0:
            continue
        start = min(max(0.0, frame.time), max(0.0, metadata.duration - clip_seconds))
        match_score, matched = _keyword_match_score(shot, frame.source_file)
        combined = match_score * 0.65 + frame.quality_score * 0.35
        if matched:
            reason = f"关键词命中: {'、'.join(matched[:4])}; {frame.reason}"
        else:
            reason = f"替代素材: 未命中关键词，按画质补位; {frame.reason}"
        ranked.append(
            Candidate(
                shot_name=shot.name,
                source_file=frame.source_file,
                start_time=round(start, 3),
                end_time=round(start + clip_seconds, 3),
                score=round(combined, 3),
                reason=reason,
                thumbnail_file=frame.thumbnail_file,
                quality_score=round(frame.quality_score, 3),
                match_score=round(match_score, 3),
            )
        )

    ranked.sort(key=lambda item: item.score, reverse=True)
    return _select_spaced_candidates(ranked, per_shot=per_shot, clip_seconds=clip_seconds)


def _select_spaced_candidates(
    ranked: Sequence[Candidate],
    *,
    per_shot: int,
    clip_seconds: float,
) -> list[Candidate]:
    selected: list[Candidate] = []
    for candidate in ranked:
        if len(selected) >= per_shot:
            break
        too_close = any(
            candidate.source_file == existing.source_file
            and abs(candidate.start_time - existing.start_time) < clip_seconds
            for existing in selected
        )
        if not too_close:
            selected.append(candidate)

    if len(selected) < per_shot:
        for candidate in ranked:
            if len(selected) >= per_shot:
                break
            if candidate not in selected:
                selected.append(candidate)
    return selected


def _keywords_for_shot(shot: ShotSpec) -> list[str]:
    values: list[str] = []
    values.extend(shot.asset_keywords)
    values.extend(SHOT_ALIASES.get(shot.name, []))
    values.extend(_split_search_text(shot.visual))
    values.extend(_split_search_text(shot.screen_text))
    deduped: list[str] = []
    seen: set[str] = set()
    for value in values:
        normalized = value.strip().casefold()
        if normalized and normalized not in seen:
            deduped.append(value.strip())
            seen.add(normalized)
    return deduped


def _split_search_text(value: str) -> list[str]:
    parts = re.split(r"[\s,，、:：;；|｜/]+", value)
    return [part.strip() for part in parts if len(part.strip()) >= 2]


def _keyword_match_score(shot: ShotSpec, path: Path) -> tuple[float, list[str]]:
    text = f"{path.stem} {path.parent.name}".casefold()
    matched: list[str] = []
    score = 0.0
    for keyword in _keywords_for_shot(shot):
        normalized = keyword.casefold().strip()
        if not normalized:
            continue
        if normalized in text:
            matched.append(keyword)
            score += 35.0 if len(normalized) >= 2 else 20.0
            continue
        tokens = [token for token in re.split(r"[\s_\-]+", normalized) if token]
        if len(tokens) > 1 and all(token in text for token in tokens):
            matched.append(keyword)
            score += 28.0
    return min(100.0, score), matched


def run_shot_selection(
    *,
    script_path: str | Path,
    output_dir: str | Path,
    video_dirs: Sequence[str | Path] | None = None,
    source_files: Sequence[str | Path] | None = None,
    clip_seconds: float = 3.0,
    candidates_per_shot: int = 3,
    sample_every: float = 1.0,
    preset: str = "veryfast",
    crf: int = 20,
) -> SelectionResult:
    require_media_tools()
    script = Path(script_path).expanduser().resolve()
    if not script.is_file():
        raise FileNotFoundError(f"分镜脚本不存在：{script}")
    shots = parse_shot_specs(script.read_text(encoding="utf-8-sig"))
    if not shots:
        raise ValueError("分镜脚本中没有解析到 shot")

    output = Path(output_dir).expanduser().resolve()
    thumbnails_dir = output / "thumbnails"
    candidates_dir = output / "candidates"
    preview_frames_dir = output / "preview_frames"
    for directory in (output, thumbnails_dir, candidates_dir, preview_frames_dir):
        directory.mkdir(parents=True, exist_ok=True)

    sources = discover_source_videos(video_dirs, source_files)
    metadata_list = [probe_video_metadata(path) for path in sources]
    metadata_by_path = {item.path: item for item in metadata_list}
    _write_metadata_json(metadata_list, output / "source_metadata.json")

    frames: list[FrameAnalysis] = []
    for metadata in metadata_list:
        frames.extend(
            extract_and_score_thumbnails(
                metadata,
                thumbnails_dir,
                sample_every=sample_every,
            )
        )

    exported: list[Candidate] = []
    missing_lines: list[str] = [_clip_status_line()]
    for shot in shots:
        selected = select_candidates_for_shot(
            shot,
            frames,
            metadata_by_path,
            clip_seconds=clip_seconds,
            per_shot=candidates_per_shot,
        )
        if not selected or selected[0].match_score < 25:
            missing_lines.append(f"{shot.name}: 替代素材或弱匹配")
        for index, candidate in enumerate(selected, start=1):
            output_file = candidates_dir / f"{shot.name}_candidate_{index:02d}.mp4"
            rendered = _render_candidate_clip(
                candidate,
                metadata_by_path[candidate.source_file],
                output_file,
                clip_seconds=clip_seconds,
                preset=preset,
                crf=crf,
            )
            preview = preview_frames_dir / f"{shot.name}_candidate_{index:02d}.jpg"
            _extract_first_frame(rendered, preview)
            exported.append(replace(candidate, output_file=rendered))

    candidates_csv = output / "shot_candidates.csv"
    shot_list_csv = output / "shot_list.csv"
    _write_candidates_csv(exported, candidates_csv)
    shutil.copyfile(candidates_csv, shot_list_csv)
    contact_sheet = output / "preview_contact_sheet.jpg"
    _create_contact_sheet(exported, preview_frames_dir, contact_sheet, columns=candidates_per_shot)
    missing_assets_report = output / "missing_assets_report.txt"
    missing_assets_report.write_text("\n".join(missing_lines) + "\n", encoding="utf-8")

    return SelectionResult(
        output_dir=output,
        thumbnails_dir=thumbnails_dir,
        candidates_dir=candidates_dir,
        preview_frames_dir=preview_frames_dir,
        contact_sheet=contact_sheet,
        candidates_csv=candidates_csv,
        shot_list_csv=shot_list_csv,
        missing_assets_report=missing_assets_report,
        metadata_json=output / "source_metadata.json",
        total_candidates=len(exported),
    )


def _render_candidate_clip(
    candidate: Candidate,
    metadata: VideoMetadata,
    output: Path,
    *,
    clip_seconds: float,
    preset: str,
    crf: int,
) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    seek = f"{candidate.start_time:.3f}"
    duration = f"{clip_seconds:.3f}"
    input_args = (
        ["-stream_loop", "-1", "-i", str(candidate.source_file)]
        if metadata.duration < clip_seconds
        else ["-ss", seek, "-i", str(candidate.source_file)]
    )
    if metadata.width / max(1, metadata.height) >= 1.3:
        filter_graph = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,gblur=sigma=24[bg];"
            "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
            "[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=30[outv]"
        )
        command = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            *input_args,
            "-t",
            duration,
            "-filter_complex",
            filter_graph,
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
            "-movflags",
            "+faststart",
            str(output),
        ]
    else:
        video_filter = (
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,setsar=1,fps=30"
        )
        command = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            *input_args,
            "-t",
            duration,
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
            "-movflags",
            "+faststart",
            str(output),
        ]
    run_media_command(command, description=f"导出候选片段 {output.name}")
    return output


def _extract_first_frame(video: Path, output: Path) -> None:
    run_media_command(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(video),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(output),
        ],
        description=f"导出预览帧 {video.name}",
    )


def _write_candidates_csv(candidates: Sequence[Candidate], output: Path) -> None:
    with output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "shot_name",
                "source_file",
                "start_time",
                "end_time",
                "score",
                "reason",
                "output_file",
            ],
        )
        writer.writeheader()
        for candidate in candidates:
            writer.writerow(
                {
                    "shot_name": candidate.shot_name,
                    "source_file": str(candidate.source_file),
                    "start_time": f"{candidate.start_time:.2f}",
                    "end_time": f"{candidate.end_time:.2f}",
                    "score": f"{candidate.score:.2f}",
                    "reason": candidate.reason,
                    "output_file": str(candidate.output_file or ""),
                }
            )


def _write_metadata_json(metadata: Sequence[VideoMetadata], output: Path) -> None:
    payload = [{**asdict(item), "path": str(item.path)} for item in metadata]
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _create_contact_sheet(
    candidates: Sequence[Candidate],
    preview_frames_dir: Path,
    output: Path,
    *,
    columns: int,
) -> None:
    if not candidates:
        Image.new("RGB", (640, 360), "white").save(output, quality=92)
        return

    tile_w = 240
    tile_h = 427
    label_h = 42
    margin = 10
    rows = math.ceil(len(candidates) / columns)
    sheet_w = columns * tile_w + (columns + 1) * margin
    sheet_h = rows * (tile_h + label_h) + (rows + 1) * margin
    sheet = Image.new("RGB", (sheet_w, sheet_h), (245, 245, 245))
    draw = ImageDraw.Draw(sheet)
    font = _load_contact_sheet_font(18)

    shot_counts: dict[str, int] = {}
    for index, candidate in enumerate(candidates):
        shot_counts[candidate.shot_name] = shot_counts.get(candidate.shot_name, 0) + 1
        candidate_number = shot_counts[candidate.shot_name]
        row = index // columns
        col = index % columns
        x = margin + col * (tile_w + margin)
        y = margin + row * (tile_h + label_h + margin)
        preview = preview_frames_dir / f"{candidate.shot_name}_candidate_{candidate_number:02d}.jpg"
        with Image.open(preview).convert("RGB") as image:
            image.thumbnail((tile_w, tile_h), Image.Resampling.LANCZOS)
            frame = Image.new("RGB", (tile_w, tile_h), (20, 20, 20))
            ox = (tile_w - image.width) // 2
            oy = (tile_h - image.height) // 2
            frame.paste(image, (ox, oy))
            sheet.paste(frame, (x, y + label_h))
        draw.rectangle((x, y, x + tile_w, y + label_h), fill=(25, 25, 25))
        label = f"{candidate.shot_name} #{candidate_number}  {candidate.score:.1f}"
        draw.text((x + 8, y + 10), label, fill=(255, 255, 255), font=font)

    sheet.save(output, format="JPEG", quality=92)


def _load_contact_sheet_font(size: int) -> ImageFont.ImageFont:
    candidates = [
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("C:/Windows/Fonts/simhei.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
    ]
    for path in candidates:
        if path.is_file():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def _safe_stem(path: Path) -> str:
    stem = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff._-]+", "_", path.stem)
    return stem[:80] or "video"


def _clip_status_line() -> str:
    try:
        import importlib.util

        if importlib.util.find_spec("open_clip") or importlib.util.find_spec("clip"):
            return "CLIP/OpenCLIP: 检测到本地包，但本次默认未联网下载模型；如已有本地模型可后续接入。"
    except Exception:
        pass
    return "CLIP/OpenCLIP: 本地不可用，本次使用文件名关键词 + 图像质量评分。"
