from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from travel_poster_video.shot_selector import (
    Candidate,
    FrameAnalysis,
    ShotSpec,
    VideoMetadata,
    discover_source_videos,
    parse_shot_specs,
    score_image,
    select_candidates_for_shot,
)


def test_parse_shot_specs_reads_duration_text_and_keywords():
    text = """
shot_05:
  time: 8.0-10.0
  duration: 2.0
  visual: 埃特纳火山、火山缆车
  screen_text: 欧洲活火山：埃特纳
  asset_keywords:
    - Etna volcano
    - 埃特纳火山
    - 火山
"""

    shots = parse_shot_specs(text)

    assert len(shots) == 1
    assert shots[0].name == "shot_05"
    assert shots[0].duration == 2.0
    assert shots[0].visual == "埃特纳火山、火山缆车"
    assert shots[0].screen_text == "欧洲活火山：埃特纳"
    assert shots[0].asset_keywords == ["Etna volcano", "埃特纳火山", "火山"]


def test_discover_source_videos_uses_dirs_and_explicit_files(tmp_path):
    folder = tmp_path / "素材"
    folder.mkdir()
    first = folder / "2.mp4"
    second = folder / "10.mov"
    ignored = folder / "说明.txt"
    explicit = tmp_path / "罗马.mp4"
    for path in (first, second, ignored, explicit):
        path.touch()

    videos = discover_source_videos([folder], [explicit])

    assert videos == [explicit.resolve(), first.resolve(), second.resolve()]


def test_score_image_rewards_clear_bright_vertical_frame(tmp_path):
    clear = Image.new("RGB", (360, 640), "white")
    draw = ImageDraw.Draw(clear)
    for y in range(40, 620, 20):
        draw.line((20, y, 340, y), fill="black", width=2)
    clear_path = tmp_path / "clear.jpg"
    clear.save(clear_path)

    blurred = clear.filter(ImageFilter.GaussianBlur(radius=8))
    blurred_path = tmp_path / "blurred.jpg"
    blurred.save(blurred_path)

    clear_score = score_image(clear_path)
    blurred_score = score_image(blurred_path)

    assert clear_score.total > blurred_score.total
    assert clear_score.blur_penalty < blurred_score.blur_penalty
    assert clear_score.vertical_score > 0.95


def test_score_image_penalizes_large_black_borders(tmp_path):
    image = Image.new("RGB", (640, 360), "black")
    draw = ImageDraw.Draw(image)
    draw.rectangle((100, 60, 540, 300), fill="skyblue")
    border_path = tmp_path / "border.jpg"
    image.save(border_path)

    score = score_image(border_path)

    assert score.black_border_ratio > 0.25
    assert score.total < 75


def test_select_candidates_prefers_keyword_match_and_spaced_starts(tmp_path):
    sicily = tmp_path / "西西里环岛航拍视频.mp4"
    rome = tmp_path / "罗马.mp4"
    sicily.touch()
    rome.touch()
    videos = {
        sicily: VideoMetadata(sicily, 12.0, 1920, 1080, 30.0),
        rome: VideoMetadata(rome, 12.0, 1920, 1080, 30.0),
    }
    frames = [
        FrameAnalysis(sicily, tmp_path / "a.jpg", 1.0, 80.0, "clear"),
        FrameAnalysis(sicily, tmp_path / "b.jpg", 2.0, 95.0, "clear"),
        FrameAnalysis(sicily, tmp_path / "c.jpg", 6.0, 90.0, "clear"),
        FrameAnalysis(rome, tmp_path / "d.jpg", 1.0, 100.0, "clear"),
    ]
    shot = ShotSpec(
        name="shot_04",
        duration=2.0,
        visual="西西里岛航拍",
        screen_text="多了西西里环岛",
        asset_keywords=["Sicily island", "西西里", "西西里环岛"],
    )

    candidates = select_candidates_for_shot(
        shot,
        frames,
        videos,
        clip_seconds=3.0,
        per_shot=2,
    )

    assert [candidate.source_file for candidate in candidates] == [sicily, sicily]
    assert candidates[0].start_time == 2.0
    assert candidates[1].start_time == 6.0
    assert all(isinstance(candidate, Candidate) for candidate in candidates)
    assert "关键词命中" in candidates[0].reason


def test_select_candidates_keeps_relevant_short_video_for_looped_export(tmp_path):
    map_video = tmp_path / "西西里地图1.mp4"
    map_video.touch()
    videos = {
        map_video: VideoMetadata(map_video, 1.58, 1080, 1920, 30.0),
    }
    frames = [
        FrameAnalysis(map_video, tmp_path / "map.jpg", 0.0, 70.0, "clear"),
    ]
    shot = ShotSpec(
        name="shot_13",
        duration=3.0,
        visual="最后闪产品海报或行程封面，背景用意大利地图线条",
        screen_text="评论：意大利16",
        asset_keywords=["产品海报", "行程封面", "Italy map", "意大利地图"],
    )

    candidates = select_candidates_for_shot(
        shot,
        frames,
        videos,
        clip_seconds=3.0,
        per_shot=1,
    )

    assert len(candidates) == 1
    assert candidates[0].source_file == map_video
    assert candidates[0].start_time == 0.0
    assert candidates[0].end_time == 3.0
