"""旅行镂空海报视频生成器命令行入口。"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Sequence

from PIL import Image

from .document_reader import read_itinerary
from .ffmpeg_utils import run_media_command
from .final_editor import copy_final_to_folder, render_final_edit
from .itinerary_extractor import extract_itinerary
from .models import ItineraryData
from .poster_generator import generate_overlay
from .shot_selector import run_shot_selection
from .video_blender import discover_videos, render_video


def _configure_utf8_console() -> None:
    """Codex/现代 PowerShell 使用 UTF-8，显式统一 Python 管道输出编码。"""

    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def _path_or_text(value: str) -> str | Path:
    candidate = Path(value).expanduser()
    if candidate.is_file() or candidate.suffix.lower() in {".txt", ".doc", ".docx"}:
        return candidate
    return value


def _load_itinerary_json(path: str | Path) -> ItineraryData:
    json_path = Path(path).expanduser().resolve()
    if not json_path.is_file():
        raise FileNotFoundError(f"行程 JSON 不存在：{json_path}")
    payload = json.loads(json_path.read_text(encoding="utf-8-sig"))
    return ItineraryData.model_validate(payload)


def _save_itinerary_json(data: ItineraryData, path: str | Path) -> Path:
    output = Path(path).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(data.model_dump(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return output


def _generate_preview(videos_folder: str | Path, overlay_path: Path, output: Path) -> Path:
    first_video = discover_videos(videos_folder)[0]
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="poster-preview-", dir=output.parent) as temp_name:
        background_path = Path(temp_name) / "background.png"
        run_media_command(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(first_video),
                "-frames:v",
                "1",
                "-vf",
                "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
                str(background_path),
            ],
            description="生成海报预览背景",
        )
        with Image.open(background_path).convert("RGBA") as background:
            with Image.open(overlay_path).convert("RGBA") as overlay:
                preview = Image.alpha_composite(background, overlay).convert("RGB")
                preview.save(output, format="JPEG", quality=92)
    return output


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="travel-poster-video",
        description="从中文旅行行程和本地视频素材生成固定镂空海报短视频",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    extract_parser = subparsers.add_parser("extract", help="只提炼行程 JSON")
    extract_parser.add_argument("--itinerary", required=True, help="行程文本或 TXT/DOCX 路径")
    extract_parser.add_argument("--output", required=True, help="输出 itinerary.json 路径")

    poster_parser = subparsers.add_parser("poster", help="从 JSON 生成透明海报")
    poster_parser.add_argument("--json", required=True, help="行程 JSON 路径")
    poster_parser.add_argument("--output", required=True, help="输出 overlay.png 路径")
    poster_parser.add_argument("--font", help="可选的中文字体文件路径")

    render_parser = subparsers.add_parser("render", help="使用现有海报合成视频")
    render_parser.add_argument("--videos", required=True, help="风景视频素材文件夹")
    render_parser.add_argument("--overlay", required=True, help="透明 overlay.png 路径")
    render_parser.add_argument("--output", required=True, help="最终 MP4 路径")
    render_parser.add_argument("--preset", default="medium", help="FFmpeg x264 preset")

    select_parser = subparsers.add_parser("select-shots", help="根据分镜脚本自动筛选候选片段")
    select_parser.add_argument("--script", required=True, help="分镜脚本文本路径")
    select_parser.add_argument(
        "--videos",
        action="append",
        default=[],
        help="素材目录，可重复传入；不存在的目录会被跳过",
    )
    select_parser.add_argument(
        "--source-file",
        action="append",
        default=[],
        help="明确指定的视频文件，可重复传入",
    )
    select_parser.add_argument("--output-dir", required=True, help="候选片段输出目录")
    select_parser.add_argument("--clip-seconds", type=float, default=3.0, help="每个候选片段秒数")
    select_parser.add_argument("--candidates-per-shot", type=int, default=3, help="每个 shot 输出候选数量")
    select_parser.add_argument("--sample-every", type=float, default=1.0, help="每隔多少秒抽一帧")
    select_parser.add_argument("--preset", default="veryfast", help="FFmpeg x264 preset")
    select_parser.add_argument("--crf", type=int, default=20, help="FFmpeg x264 CRF")

    final_parser = subparsers.add_parser("render-final", help="从候选片段合成28秒最终视频")
    final_parser.add_argument("--candidates-dir", required=True, help="候选片段目录")
    final_parser.add_argument("--voiceover", required=True, help="口播视频或音频文件")
    final_parser.add_argument("--output", required=True, help="最终 MP4 路径")
    final_parser.add_argument("--work-dir", required=True, help="中间文件目录")
    final_parser.add_argument("--copy-to", help="可选：额外复制到这个文件夹")
    final_parser.add_argument("--preset", default="veryfast", help="FFmpeg x264 preset")
    final_parser.add_argument("--crf", type=int, default=20, help="FFmpeg x264 CRF")

    all_parser = subparsers.add_parser("all", help="提炼、制图并合成完整视频")
    all_parser.add_argument("--itinerary", required=True, help="行程文本或 TXT/DOCX 路径")
    all_parser.add_argument("--videos", required=True, help="风景视频素材文件夹")
    all_parser.add_argument("--output-dir", required=True, help="全部结果的输出目录")
    all_parser.add_argument("--font", help="可选的中文字体文件路径")
    all_parser.add_argument("--preset", default="medium", help="FFmpeg x264 preset")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    _configure_utf8_console()
    args = build_parser().parse_args(argv)

    if args.command == "extract":
        text = read_itinerary(_path_or_text(args.itinerary))
        data = extract_itinerary(text)
        output = _save_itinerary_json(data, args.output)
        print(f"行程 JSON：{output}")
        return 0

    if args.command == "poster":
        data = _load_itinerary_json(args.json)
        output = generate_overlay(data, args.output, font_path=args.font)
        print(f"透明海报：{output}")
        return 0

    if args.command == "render":
        output = render_video(args.videos, args.overlay, args.output, preset=args.preset)
        print(f"最终视频：{output}")
        return 0

    if args.command == "select-shots":
        result = run_shot_selection(
            script_path=args.script,
            output_dir=args.output_dir,
            video_dirs=args.videos,
            source_files=args.source_file,
            clip_seconds=args.clip_seconds,
            candidates_per_shot=args.candidates_per_shot,
            sample_every=args.sample_every,
            preset=args.preset,
            crf=args.crf,
        )
        print(f"候选片段目录：{result.candidates_dir}")
        print(f"预览拼图：{result.contact_sheet}")
        print(f"候选表：{result.candidates_csv}")
        print(f"候选数量：{result.total_candidates}")
        return 0

    if args.command == "render-final":
        result = render_final_edit(
            candidates_dir=args.candidates_dir,
            voiceover_file=args.voiceover,
            output_file=args.output,
            working_dir=args.work_dir,
            preset=args.preset,
            crf=args.crf,
        )
        print(f"最终视频：{result.output_file}")
        print(f"时间轴：{result.timeline_json}")
        if args.copy_to:
            copied = copy_final_to_folder(result.output_file, args.copy_to)
            print(f"已复制：{copied}")
        return 0

    if args.command == "all":
        output_dir = Path(args.output_dir).expanduser().resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        print("[1/3] 正在提炼行程……")
        text = read_itinerary(_path_or_text(args.itinerary))
        data = extract_itinerary(text)
        json_path = _save_itinerary_json(data, output_dir / "itinerary.json")

        print("[2/3] 正在生成透明海报……")
        overlay_path = generate_overlay(
            data, output_dir / "overlay.png", font_path=args.font
        )
        preview_path = _generate_preview(
            args.videos, overlay_path, output_dir / "overlay_preview.jpg"
        )

        print("[3/3] 正在拼接素材并叠加海报……")
        video_path = render_video(
            args.videos,
            overlay_path,
            output_dir / "final_video.mp4",
            preset=args.preset,
        )
        print(f"行程 JSON：{json_path}")
        print(f"海报预览：{preview_path}")
        print(f"最终视频：{video_path}")
        return 0

    raise AssertionError(f"未处理的命令：{args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
