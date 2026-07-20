from __future__ import annotations

import json
import subprocess
import sys

import pytest
from PIL import Image

from travel_poster_video.cli import build_parser, main


def test_all_command_requires_itinerary_videos_and_output():
    parser = build_parser()

    with pytest.raises(SystemExit):
        parser.parse_args(["all", "--itinerary", "行程.txt"])


def test_render_command_parses_required_paths():
    args = build_parser().parse_args(
        [
            "render",
            "--videos",
            "素材",
            "--overlay",
            "overlay.png",
            "--output",
            "final.mp4",
        ]
    )

    assert args.command == "render"
    assert args.output == "final.mp4"


def test_select_shots_command_parses_sources_and_output():
    args = build_parser().parse_args(
        [
            "select-shots",
            "--script",
            "script.txt",
            "--videos",
            "素材",
            "--source-file",
            "罗马.mp4",
            "--output-dir",
            "out",
        ]
    )

    assert args.command == "select-shots"
    assert args.script == "script.txt"
    assert args.videos == ["素材"]
    assert args.source_file == ["罗马.mp4"]
    assert args.output_dir == "out"


def test_poster_command_generates_png(valid_payload, tmp_path):
    json_path = tmp_path / "itinerary.json"
    json_path.write_text(json.dumps(valid_payload, ensure_ascii=False), encoding="utf-8")
    output = tmp_path / "overlay.png"

    exit_code = main(
        ["poster", "--json", str(json_path), "--output", str(output)]
    )

    assert exit_code == 0
    assert output.is_file()
    with Image.open(output) as image:
        assert image.mode == "RGBA"
        assert image.size == (1080, 1920)


def test_module_help_is_utf8_for_powershell_capture():
    result = subprocess.run(
        [sys.executable, "-m", "travel_poster_video.cli", "--help"],
        capture_output=True,
        check=True,
    )

    help_text = result.stdout.decode("utf-8")
    assert "旅行" in help_text
    assert "透明海报" in help_text
