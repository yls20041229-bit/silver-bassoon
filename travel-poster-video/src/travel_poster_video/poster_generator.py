"""生成固定在视频前景的 1080×1920 RGBA 镂空海报。"""

from __future__ import annotations

import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .font_manager import find_chinese_font
from .models import ItineraryData, Section


WIDTH = 1080
HEIGHT = 1920
TOP_END = 400
BOTTOM_START = 1105
BOTTOM_END = 1770
GOLD = (244, 183, 32, 255)


def _font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size)


def _text_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> float:
    box = draw.textbbox((0, 0), text, font=font, stroke_width=0)
    return box[2] - box[0]


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
) -> list[str]:
    """按实际像素宽度逐字换行，兼容连续中文和少量英文数字。"""

    lines: list[str] = []
    for paragraph in text.splitlines() or [text]:
        current = ""
        for char in paragraph.strip():
            candidate = current + char
            if current and _text_width(draw, candidate, font) > max_width:
                lines.append(current)
                current = char
            else:
                current = candidate
        if current:
            lines.append(current)
    return lines or [""]


def _fit_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font_path: Path,
    *,
    max_width: int,
    max_lines: int,
    max_size: int,
    min_size: int,
) -> tuple[ImageFont.FreeTypeFont, list[str]]:
    for size in range(max_size, min_size - 1, -2):
        font = _font(font_path, size)
        lines = _wrap_text(draw, text, font, max_width)
        if len(lines) <= max_lines:
            return font, lines
    raise ValueError(f"文案过长，最小字号 {min_size} 仍无法排版：{text}")


def _draw_centered_lines(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    font: ImageFont.FreeTypeFont,
    center_x: int,
    y: int,
    *,
    fill: tuple[int, int, int, int],
    spacing: int = 6,
    stroke_width: int = 0,
    stroke_fill: tuple[int, int, int, int] = (0, 0, 0, 255),
) -> int:
    current_y = y
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font, stroke_width=stroke_width)
        height = bbox[3] - bbox[1]
        draw.text(
            (center_x, current_y),
            line,
            font=font,
            fill=fill,
            anchor="ma",
            stroke_width=stroke_width,
            stroke_fill=stroke_fill,
        )
        current_y += height + spacing
    return current_y


def _draw_section(
    draw: ImageDraw.ImageDraw,
    section: Section,
    font_path: Path,
    y: int,
    *,
    x: int = 60,
    max_width: int = 960,
    title_max_size: int = 43,
    title_min_size: int = 28,
    detail_max_size: int = 34,
    detail_min_size: int = 20,
    detail_max_lines: int = 3,
    section_gap: int = 18,
) -> int:
    clean_title = _strip_layout_icons(section.title)
    title_font, title_lines = _fit_text(
        draw,
        clean_title,
        font_path,
        max_width=max_width,
        max_lines=1,
        max_size=title_max_size,
        min_size=title_min_size,
    )
    draw.text(
        (x, y),
        title_lines[0],
        font=title_font,
        fill=(225, 25, 24, 255),
        stroke_width=3,
        stroke_fill=(255, 255, 255, 255),
    )
    title_box = draw.textbbox((x, y), title_lines[0], font=title_font, stroke_width=3)
    y = title_box[3] + 12
    detail_font, detail_lines = _fit_text(
        draw,
        section.detail,
        font_path,
        max_width=max_width,
        max_lines=detail_max_lines,
        max_size=detail_max_size,
        min_size=detail_min_size,
    )
    for line in detail_lines:
        draw.text((x, y), line, font=detail_font, fill=(18, 18, 18, 255))
        box = draw.textbbox((x, y), line, font=detail_font)
        y = box[3] + 5
    return y + section_gap


def _strip_layout_icons(text: str) -> str:
    """移除中文字体不支持的装饰 Emoji，保留其后的槽位文案。"""

    cleaned = text
    for icon in ("🛑", "⚠️", "⚠", "🏆", "🏰", "📍", "➔", "→"):
        cleaned = cleaned.replace(icon, " ")
    return re.sub(r"\s+", " ", cleaned).strip()


def _split_duration(duration: str) -> tuple[str, str]:
    """把“7-11月（含国庆）16天”拆成班期和醒目的天数。"""

    cleaned = _strip_layout_icons(duration)
    cleaned = re.sub(r"^出发团期\s*[:：]\s*", "", cleaned)
    match = re.search(r"(\d+\s*天(?:\s*\d+\s*晚)?)\s*$", cleaned)
    if not match:
        return cleaned.strip(), ""
    period = cleaned[: match.start()].strip(" ，,｜|/-")
    return period, re.sub(r"\s+", "", match.group(1))


def _draw_tag_ribbon(draw: ImageDraw.ImageDraw, tags: str, font_path: Path) -> None:
    tokens = [
        token
        for token in re.split(r"[｜|\s]+", _strip_layout_icons(tags))
        if token
    ]
    if not tokens:
        return
    for size in range(50, 31, -2):
        font = _font(font_path, size)
        widths = [_text_width(draw, token, font) + 30 for token in tokens]
        if sum(widths) + 10 * (len(tokens) - 1) <= 1010:
            break
    total = int(sum(widths) + 10 * (len(tokens) - 1))
    x = (WIDTH - total) // 2
    for token, token_width in zip(tokens, widths, strict=True):
        right = int(x + token_width)
        draw.rounded_rectangle(
            (x, 420, right, 505),
            radius=12,
            fill=(35, 142, 76, 250),
            outline=(222, 186, 60, 255),
            width=3,
        )
        draw.text(
            ((x + right) // 2, 432),
            token,
            font=font,
            fill=(255, 255, 255, 255),
            anchor="ma",
            stroke_width=2,
            stroke_fill=(12, 83, 42, 255),
        )
        x = right + 10


def _sections(itinerary: ItineraryData) -> list[Section]:
    items = [itinerary.section_1, itinerary.section_2, itinerary.section_3]
    if itinerary.section_4 is not None:
        items.append(itinerary.section_4)
    return items


def generate_overlay(
    itinerary: ItineraryData,
    output_path: str | Path,
    *,
    font_path: str | Path | None = None,
) -> Path:
    """把结构化行程绘制成带 Alpha 通道的固定前景海报。"""

    resolved_font = find_chinese_font(font_path)
    output = Path(output_path).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    image = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    title_font, title_lines = _fit_text(
        draw,
        itinerary.top_title,
        resolved_font,
        max_width=945,
        max_lines=1,
        max_size=96,
        min_size=52,
    )
    _draw_centered_lines(
        draw,
        title_lines,
        title_font,
        WIDTH // 2,
        82,
        fill=(255, 224, 35, 255),
        stroke_width=8,
    )

    sub_font, sub_lines = _fit_text(
        draw,
        itinerary.sub_title,
        resolved_font,
        max_width=890,
        max_lines=2,
        max_size=34,
        min_size=24,
    )
    draw.rectangle((70, 250, 1010, 370), fill=(255, 255, 255, 245))
    _draw_centered_lines(
        draw, sub_lines, sub_font, WIDTH // 2, 265, fill=(25, 25, 25, 255), spacing=3
    )

    _draw_tag_ribbon(draw, itinerary.tags, resolved_font)

    period, days = _split_duration(itinerary.duration)
    period_text = f"出发团期：{period}"
    period_font, period_lines = _fit_text(
        draw,
        period_text,
        resolved_font,
        max_width=680,
        max_lines=1,
        max_size=63,
        min_size=42,
    )
    _draw_centered_lines(
        draw,
        period_lines,
        period_font,
        350,
        555,
        fill=(215, 52, 30, 255),
        stroke_width=4,
        stroke_fill=(255, 255, 255, 255),
    )
    if days:
        days_font, days_lines = _fit_text(
            draw,
            days,
            resolved_font,
            max_width=400,
            max_lines=1,
            max_size=110,
            min_size=68,
        )
        _draw_centered_lines(
            draw,
            days_lines,
            days_font,
            850,
            525,
            fill=(255, 225, 22, 255),
            stroke_width=8,
            stroke_fill=(0, 0, 0, 255),
        )

    # 样片中的卖点位于金色详情板上方，字号大且不使用项目符号。
    selling_font = _font(resolved_font, 47)
    selling_y = 885
    for point in itinerary.left_selling_points:
        lines = _wrap_text(draw, point, selling_font, 585)
        for line in lines:
            draw.text(
                (80, selling_y),
                line,
                font=selling_font,
                fill=(255, 255, 255, 255),
                stroke_width=1,
                stroke_fill=(0, 0, 0, 170),
            )
            selling_y += 66
        selling_y += 2

    # 同款金色详情板只覆盖中下部，CTA 独立放在板外。
    draw.rectangle((0, BOTTOM_START, WIDTH, BOTTOM_END), fill=(232, 178, 28, 190))
    draw.rectangle((0, BOTTOM_START, WIDTH, BOTTOM_START + 5), fill=GOLD)

    y = BOTTOM_START + 42
    all_sections = _sections(itinerary)
    if len(all_sections) >= 4:
        section_args = {
            "title_max_size": 34,
            "title_min_size": 24,
            "detail_max_size": 25,
            "detail_min_size": 18,
            "detail_max_lines": 2,
            "section_gap": 10,
        }
    else:
        section_args = {}
    for section in all_sections:
        y = _draw_section(draw, section, resolved_font, y, **section_args)

    image.save(output, format="PNG")
    return output
