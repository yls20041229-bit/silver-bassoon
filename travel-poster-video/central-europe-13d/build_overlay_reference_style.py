from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
OVERLAY_OUT = ROOT / "中欧三国风华_参考片同款前景_v9_金色舒展排版版.png"

W, H = 1080, 1920
FONT_REGULAR = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

YELLOW = (255, 216, 24, 255)
WHITE = (252, 252, 250, 255)
INK = (22, 22, 20, 255)
RED = (207, 51, 38, 255)
BADGE_FILL = (244, 183, 39, 242)
BADGE_EDGE = (239, 103, 23, 255)
DOC_GOLD = (238, 196, 94, 255)
DOC_WHITE = (250, 249, 245, 255)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size)


def fit_font(draw: ImageDraw.ImageDraw, text: str, width: int, start: int, minimum: int) -> ImageFont.FreeTypeFont:
    for size in range(start, minimum - 1, -2):
        candidate = font(size, True)
        box = draw.textbbox((0, 0), text, font=candidate, stroke_width=8)
        if box[2] - box[0] <= width:
            return candidate
    return font(minimum, True)


def centered(
    draw: ImageDraw.ImageDraw,
    y: int,
    text: str,
    fnt: ImageFont.FreeTypeFont,
    fill,
    stroke: int = 0,
    stroke_fill=(0, 0, 0, 255),
) -> None:
    draw.text(
        (W // 2, y),
        text,
        font=fnt,
        fill=fill,
        anchor="ma",
        stroke_width=stroke,
        stroke_fill=stroke_fill,
    )


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for ch in text:
        trial = current + ch
        box = draw.textbbox((0, 0), trial, font=fnt)
        if current and box[2] - box[0] > max_width:
            lines.append(current)
            current = ch
        else:
            current = trial
    if current:
        lines.append(current)
    return lines


def badge(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str, size: int) -> None:
    draw.rounded_rectangle(box, radius=14, fill=BADGE_FILL, outline=BADGE_EDGE, width=4)
    x1, y1, x2, y2 = box
    draw.text(
        ((x1 + x2) // 2, (y1 + y2) // 2),
        text,
        font=font(size, True),
        fill=WHITE,
        anchor="mm",
        stroke_width=4,
        stroke_fill=BADGE_EDGE,
    )


def shadow_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    fnt: ImageFont.FreeTypeFont,
    fill,
) -> None:
    """纪录片字幕使用轻微阴影，不使用厚描边或卡片。"""
    x, y = xy
    draw.text((x + 3, y + 3), text, font=fnt, fill=(0, 0, 0, 185))
    draw.text((x, y), text, font=fnt, fill=fill)


def mixed_line(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    parts: list[tuple[str, tuple[int, int, int, int]]],
) -> None:
    """在同一行中仅用金色强调一个关键词，其余保持白色。"""
    body = font(34, False)
    cursor = x
    for text, color in parts:
        shadow_text(draw, (int(cursor), y), text, body, color)
        cursor += draw.textlength(text, font=body)


def documentary_section(
    draw: ImageDraw.ImageDraw,
    y: int,
    chapter: str,
    title: str,
    lines: list[list[tuple[str, tuple[int, int, int, int]]]],
) -> None:
    """固定左对齐章节结构：金色编号、白色标题、正文和短金线。"""
    draw.rounded_rectangle((48, y + 7, 54, y + 48), radius=3, fill=DOC_GOLD)
    shadow_text(draw, (72, y), title, font(46, True), DOC_WHITE)
    shadow_text(draw, (995, y + 8), chapter, font(26, True), DOC_GOLD)
    for index, parts in enumerate(lines):
        mixed_line(draw, 72, y + 59 + index * 44, parts)
    accent_y = y + 59 + len(lines) * 44 + 7
    draw.rounded_rectangle((72, accent_y, 166, accent_y + 3), radius=2, fill=(238, 196, 94, 190))


def fit_body_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    width: int = 1000,
    start: int = 37,
    minimum: int = 31,
) -> ImageFont.FreeTypeFont:
    """让金色区正文尽量保持大字，同时保证完整落在手机安全宽度内。"""
    for size in range(start, minimum - 1, -1):
        candidate = font(size, True)
        box = draw.textbbox((0, 0), text, font=candidate, stroke_width=1)
        if box[2] - box[0] <= width:
            return candidate
    return font(minimum, True)


def gold_section(
    draw: ImageDraw.ImageDraw,
    y: int,
    title: str,
    line_1: str,
    line_2: str,
    show_divider: bool = True,
) -> None:
    """纵向舒展的信息段：红色标题、两行深色正文和一条轻分隔线。"""
    draw.rounded_rectangle((28, y + 4, 35, y + 48), radius=3, fill=(137, 35, 28, 230))
    draw.text(
        (48, y),
        title,
        font=font(42, True),
        fill=RED,
        stroke_width=4,
        stroke_fill=WHITE,
    )
    for text, text_y in ((line_1, y + 54), (line_2, y + 98)):
        body_font = fit_body_font(draw, text)
        draw.text(
            (40, text_y),
            text,
            font=body_font,
            fill=(38, 31, 24, 255),
            stroke_width=1,
            stroke_fill=(255, 239, 185, 185),
        )
    if show_divider:
        draw.line((28, y + 148, 1052, y + 148), fill=(91, 62, 14, 150), width=2)


def build_overlay() -> Image.Image:
    # Reference style: scenery remains full-screen; only information blocks are opaque/translucent.
    image = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    title = "中欧三国风华"
    centered(draw, 55, title, fit_font(draw, title, 955, 132, 94), YELLOW, 10)

    draw.rectangle((26, 248, 1054, 372), fill=(250, 250, 250, 248))
    centered(draw, 276, "德国 · 奥地利 · 捷克｜13天深度游", font(46, True), INK)

    badge(draw, (44, 421, 405, 505), "海南航空直飞", 44)
    badge(draw, (416, 421, 705, 505), "无购物", 49)
    badge(draw, (716, 421, 1038, 505), "一价全含", 47)

    draw.text(
        (64, 584),
        "出发团期：9月22日｜10月11日",
        font=font(43, True),
        fill=RED,
        stroke_width=5,
        stroke_fill=WHITE,
    )
    draw.text(
        (1000, 548),
        "13天",
        font=font(102, True),
        fill=YELLOW,
        anchor="ra",
        stroke_width=10,
        stroke_fill=(0, 0, 0, 255),
    )

    advantages = [
        "北京往返直飞｜海南航空国际航班",
        "全程四星酒店｜Booking评分≥7.5",
        "全程含餐｜7菜1汤＋4次特色餐",
    ]
    for index, text in enumerate(advantages):
        draw.text(
            (16, 892 + index * 70),
            text,
            font=font(45, True),
            fill=WHITE,
            stroke_width=4,
            stroke_fill=(0, 0, 0, 235),
        )

    # 金色半透明信息区：保留整块金色背景，改为四段纵向舒展排版。
    gradient = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gradient_draw = ImageDraw.Draw(gradient)
    gradient_start = 1084
    gradient_end = 1768
    for y in range(gradient_start, gradient_end):
        ratio = (y - gradient_start) / (gradient_end - gradient_start)
        # 上浅下深的暖金色，保留背景纹理并承托深色正文。
        alpha = int(168 + (198 - 168) * ratio)
        gradient_draw.line((0, y, W, y), fill=(188, 139, 20, alpha))
    gradient_draw.line((0, gradient_start, W, gradient_start), fill=(246, 190, 30, 235), width=5)
    image.alpha_composite(gradient)
    draw = ImageDraw.Draw(image)

    gold_section(
        draw,
        1112,
        "皇家建筑巡礼",
        "布拉格城堡｜维也纳金色大厅｜美泉宫",
        "茨温格宫｜宁芬堡宫｜五大宫殿全部入内",
    )
    gold_section(
        draw,
        1270,
        "世界遗产漫游",
        "哈尔施塔特湖区｜瓦豪河谷｜克鲁姆洛夫",
        "莱茵河谷｜罗腾堡古城｜童话小镇慢游",
    )
    gold_section(
        draw,
        1428,
        "臻选体验升级",
        "伏尔塔瓦河游船｜莱茵河游船｜维也纳皇家马车",
        "皮尔森啤酒品鉴｜哈尔施塔特盐矿探秘",
    )
    gold_section(
        draw,
        1586,
        "食宿交通全面升级",
        "45座舒适大巴｜空座率近50%｜司机导游服务费已含",
        "全程四星酒店｜全程含餐｜境外无自费",
        show_divider=False,
    )
    return image


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    overlay = build_overlay()
    overlay.save(OVERLAY_OUT)
    print(OVERLAY_OUT)


if __name__ == "__main__":
    main()
