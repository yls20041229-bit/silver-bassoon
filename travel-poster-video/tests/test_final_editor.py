from __future__ import annotations

from PIL import Image

from travel_poster_video.final_editor import (
    DEFAULT_TIMELINE,
    build_audio_filter,
    render_overlay_image,
    timeline_duration,
)


def test_default_timeline_totals_28_seconds():
    assert timeline_duration(DEFAULT_TIMELINE) == 28.0
    assert DEFAULT_TIMELINE[0].shot_name == "shot_01"
    assert DEFAULT_TIMELINE[-1].shot_name == "shot_13"


def test_build_audio_filter_speeds_long_voiceover_to_target():
    audio_filter = build_audio_filter(source_duration=36.478005, target_duration=28.0)

    assert "atempo=1.302786" in audio_filter
    assert "atrim=0:36.478005" in audio_filter


def test_render_overlay_image_creates_text_layer(tmp_path):
    output = tmp_path / "overlay.png"

    render_overlay_image(DEFAULT_TIMELINE[-1], output)

    assert output.is_file()
    with Image.open(output) as image:
        assert image.mode == "RGBA"
        assert image.size == (1080, 1920)
        alpha = image.getchannel("A")
        assert alpha.getbbox() is not None
