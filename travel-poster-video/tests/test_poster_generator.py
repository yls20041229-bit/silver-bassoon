from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from travel_poster_video.font_manager import find_chinese_font
from travel_poster_video.models import ItineraryData
from travel_poster_video.poster_generator import _split_duration, generate_overlay


@pytest.fixture
def chinese_font() -> Path:
    try:
        return find_chinese_font()
    except FileNotFoundError as exc:
        pytest.skip(str(exc))


def test_overlay_has_expected_size_and_transparent_window(
    valid_payload, tmp_path, chinese_font
):
    output = tmp_path / "overlay.png"

    generate_overlay(ItineraryData.model_validate(valid_payload), output, font_path=chinese_font)

    image = Image.open(output)
    assert image.mode == "RGBA"
    assert image.size == (1080, 1920)
    assert image.getpixel((900, 900))[3] == 0
    # 样片顶部没有整块黑色遮罩；远离标题的左上区域必须透明。
    assert image.getpixel((20, 200))[3] == 0
    # 白色副标题条是独立元素。
    assert image.getpixel((80, 300))[3] > 0
    assert image.getpixel((900, 1600))[3] > 0


def test_overlay_contains_gold_separator_and_visible_chinese(
    valid_payload, tmp_path, chinese_font
):
    output = tmp_path / "overlay.png"
    generate_overlay(ItineraryData.model_validate(valid_payload), output, font_path=chinese_font)
    image = Image.open(output)

    separator = image.getpixel((540, 1105))
    assert separator[0] > 180
    assert separator[1] > 120
    assert separator[2] < 80
    assert separator[3] > 200

    # 主标题区域不能只有统一的半透明黑底，必须实际产生文字像素。
    title_colors = {
        image.getpixel((x, y))
        for x in range(100, 980, 20)
        for y in range(25, 115, 10)
    }
    assert len(title_colors) > 3


def test_reference_layout_gold_panel_starts_around_1105_and_ends_before_cta(
    valid_payload, tmp_path, chinese_font
):
    output = tmp_path / "overlay.png"
    generate_overlay(ItineraryData.model_validate(valid_payload), output, font_path=chinese_font)
    image = Image.open(output)

    assert image.getpixel((900, 1120))[3] > 0
    assert image.getpixel((900, 1760))[3] > 0
    assert image.getpixel((900, 1800))[3] == 0


def test_missing_font_has_clear_error(valid_payload, tmp_path):
    with pytest.raises(FileNotFoundError, match="字体"):
        generate_overlay(
            ItineraryData.model_validate(valid_payload),
            tmp_path / "overlay.png",
            font_path=tmp_path / "missing-font.ttf",
        )


def test_bottom_below_gold_panel_is_fully_transparent(valid_payload, tmp_path, chinese_font):
    output = tmp_path / "overlay.png"
    generate_overlay(ItineraryData.model_validate(valid_payload), output, font_path=chinese_font)
    image = Image.open(output)

    alpha = image.getchannel("A")
    assert alpha.crop((0, 1771, 1080, 1920)).getbbox() is None


def test_split_duration_supports_prefixed_12_days_10_nights():
    assert _split_duration("⚠️ 出发团期：9月26日 ➔ 12天10晚") == ("9月26日", "12天10晚")


def test_locked_uk_layout_long_text_renders(valid_payload, tmp_path, chinese_font):
    valid_payload.update(
        {
            "top_title": "【慢调英伦】英国一地深度游",
            "sub_title": "伦敦、剑桥、利兹、约克、惠特比、爱丁堡、温德米尔、曼彻斯特、伯明翰、牛津、巴斯、坎特伯雷",
            "tags": "🛑 国航直飞 全国联运 20人封顶",
            "duration": "⚠️ 出发团期：9月26日 ➔ 12天10晚",
            "left_selling_points": [
                "一价全含无自费",
                "升级4大特色美食餐",
                "全程高标四星+1晚英式庄园",
            ],
            "section_1": {
                "title": "🏆 双城连住与专属人文定制",
                "detail": "3晚伦敦市区连锁+2晚爱丁堡连住（免行李搬运）+大英博物馆明星精讲+苏格兰国立博物馆官方精讲+浪漫剑桥双学府撑篙体验+爱丁堡老城定制步行",
            },
            "section_2": {
                "title": "🏰 传奇古堡与重磅景点入内",
                "detail": "温莎城堡（入内）+爱丁堡城堡（入内）+达西庄园（入内）+牛津大学基督学院（入内）+史前神秘巨石阵（入内）",
            },
            "section_3": {
                "title": "📍 旷世绝景与英伦风情名城",
                "detail": "世界遗产湖区轻徒步+英吉利海峡多佛 white cliff+最美乡村科茨沃尔德拜伯里+斯特拉福德（莎翁故里）+约克肉铺街+坎特伯雷古城+惠特比海滨+曼彻斯特老特拉福德+比斯特购物村",
            },
        }
    )
    output = tmp_path / "locked-layout.png"

    generate_overlay(ItineraryData.model_validate(valid_payload), output, font_path=chinese_font)

    image = Image.open(output)
    assert image.size == (1080, 1920)
    assert image.getchannel("A").crop((0, 1771, 1080, 1920)).getbbox() is None
