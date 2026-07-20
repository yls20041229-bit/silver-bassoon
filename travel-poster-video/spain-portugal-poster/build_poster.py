from __future__ import annotations

from pathlib import Path
from typing import Iterable

from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(__file__).resolve().parent
HERO_PATH = ROOT / "hero-background.png"
REFERENCE_PATH = Path(
    r"C:\Users\49167\AppData\Local\Temp\codex-clipboard-b6df1b91-c24e-41db-8072-edfac4a60fac.jpg"
)
OUTPUT_PATH = ROOT / "惠玩季西葡12日_10月团期_无价格.png"

W, H = 1080, 5760
FONT_REGULAR = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_KAI = r"C:\Windows\Fonts\simkai.ttf"

CREAM = (248, 236, 211)
GOLD = (226, 177, 83)
GOLD_LIGHT = (255, 224, 147)
WARM_WHITE = (255, 250, 239)
INK = (54, 35, 28)
BURGUNDY = (125, 24, 22)
RED = (194, 44, 36)
MOSS = (65, 93, 77)


def font(size: int, bold: bool = False, kai: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_KAI if kai else (FONT_BOLD if bold else FONT_REGULAR)
    return ImageFont.truetype(path, size)


def cover(image: Image.Image, size: tuple[int, int], focus_y: float = 0.5) -> Image.Image:
    """按指定尺寸等比铺满，并允许控制竖向视觉焦点。"""
    tw, th = size
    scale = max(tw / image.width, th / image.height)
    nw, nh = round(image.width * scale), round(image.height * scale)
    resized = image.resize((nw, nh), Image.Resampling.LANCZOS)
    left = max(0, (nw - tw) // 2)
    top = max(0, min(nh - th, round((nh - th) * focus_y)))
    return resized.crop((left, top, left + tw, top + th))


def text_width(draw: ImageDraw.ImageDraw, value: str, fnt: ImageFont.FreeTypeFont) -> int:
    box = draw.textbbox((0, 0), value, font=fnt)
    return box[2] - box[0]


def wrap(draw: ImageDraw.ImageDraw, value: str, fnt: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in value.split("\n"):
        current = ""
        for ch in paragraph:
            trial = current + ch
            if current and text_width(draw, trial, fnt) > max_width:
                lines.append(current)
                current = ch
            else:
                current = trial
        lines.append(current)
    return lines


def draw_wrapped(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    value: str,
    fnt: ImageFont.FreeTypeFont,
    fill: tuple[int, ...],
    max_width: int,
    line_gap: int = 12,
    max_lines: int | None = None,
    anchor: str = "la",
) -> int:
    x, y = xy
    lines = wrap(draw, value, fnt, max_width)
    if max_lines:
        lines = lines[:max_lines]
    line_h = fnt.size + line_gap
    for i, line in enumerate(lines):
        draw.text((x, y + i * line_h), line, font=fnt, fill=fill, anchor=anchor)
    return y + len(lines) * line_h


def center_text(
    draw: ImageDraw.ImageDraw,
    y: int,
    value: str,
    fnt: ImageFont.FreeTypeFont,
    fill: tuple[int, ...],
    stroke_width: int = 0,
    stroke_fill: tuple[int, ...] | None = None,
) -> None:
    draw.text(
        (W // 2, y),
        value,
        font=fnt,
        fill=fill,
        anchor="ma",
        stroke_width=stroke_width,
        stroke_fill=stroke_fill,
    )


def rounded_panel(
    base: Image.Image,
    box: tuple[int, int, int, int],
    fill: tuple[int, int, int, int],
    radius: int = 34,
    outline: tuple[int, int, int, int] | None = None,
    width: int = 2,
    shadow: bool = True,
) -> None:
    if shadow:
        sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        x1, y1, x2, y2 = box
        sd.rounded_rectangle((x1 + 7, y1 + 12, x2 + 7, y2 + 12), radius=radius, fill=(0, 0, 0, 80))
        sh = sh.filter(ImageFilter.GaussianBlur(14))
        base.alpha_composite(sh)
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)
    base.alpha_composite(layer)


def draw_rosette(base: Image.Image, center: tuple[int, int], title: str, subtitle: str) -> None:
    cx, cy = center
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for angle_index in range(16):
        import math

        a = angle_index * math.pi / 8
        x = cx + int(math.cos(a) * 72)
        y = cy + int(math.sin(a) * 72)
        d.ellipse((x - 26, y - 26, x + 26, y + 26), fill=(224, 175, 76, 230))
    d.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), fill=(246, 229, 187, 255), outline=(150, 93, 30, 255), width=5)
    d.ellipse((cx - 57, cy - 57, cx + 57, cy + 57), outline=(188, 130, 46, 255), width=3)
    d.text((cx, cy - 16), title, font=font(31, bold=True), fill=INK, anchor="mm")
    d.text((cx, cy + 25), subtitle, font=font(19), fill=(113, 72, 36), anchor="mm")
    base.alpha_composite(layer)


def draw_feature_icon(draw: ImageDraw.ImageDraw, center: tuple[int, int], kind: str) -> None:
    x, y = center
    c = WARM_WHITE
    if kind == "plane":
        draw.polygon([(x - 48, y + 4), (x + 50, y - 10), (x + 13, y + 14), (x + 5, y + 47), (x - 10, y + 50), (x - 16, y + 19), (x - 48, y + 4)], fill=c)
        draw.polygon([(x - 18, y), (x - 43, y - 23), (x - 33, y - 29), (x + 4, y - 4)], fill=c)
    elif kind == "hotel":
        draw.rounded_rectangle((x - 48, y - 23, x + 48, y + 35), radius=8, outline=c, width=8)
        draw.line((x - 48, y + 15, x + 48, y + 15), fill=c, width=8)
        draw.rectangle((x - 32, y - 11, x - 4, y + 10), fill=c)
        draw.line((x - 48, y + 35, x - 48, y + 52), fill=c, width=8)
        draw.line((x + 48, y + 35, x + 48, y + 52), fill=c, width=8)
    elif kind == "meal":
        draw.arc((x - 48, y - 15, x + 48, y + 45), 180, 360, fill=c, width=8)
        draw.line((x - 54, y + 16, x + 54, y + 16), fill=c, width=8)
        draw.line((x, y - 28, x, y - 8), fill=c, width=8)
        draw.ellipse((x - 7, y - 35, x + 7, y - 21), fill=c)
    else:
        draw.polygon([(x - 55, y + 43), (x - 55, y + 29), (x - 42, y + 29), (x - 42, y - 23), (x, y - 50), (x + 42, y - 23), (x + 42, y + 29), (x + 55, y + 29), (x + 55, y + 43)], fill=c)
        draw.rectangle((x - 22, y - 12, x - 10, y + 22), fill=(91, 60, 44))
        draw.rectangle((x + 10, y - 12, x + 22, y + 22), fill=(91, 60, 44))


def draw_service_icon(draw: ImageDraw.ImageDraw, center: tuple[int, int], kind: str) -> None:
    x, y = center
    color = (105, 75, 50)
    draw.ellipse((x - 39, y - 39, x + 39, y + 39), outline=(173, 135, 83), width=3)
    if kind == "people":
        draw.ellipse((x - 9, y - 23, x + 9, y - 5), fill=color)
        draw.arc((x - 27, y - 8, x + 27, y + 32), 185, 355, fill=color, width=7)
    elif kind == "bus":
        draw.rounded_rectangle((x - 25, y - 20, x + 25, y + 19), radius=6, outline=color, width=5)
        draw.rectangle((x - 17, y - 12, x + 17, y + 2), fill=color)
        draw.ellipse((x - 20, y + 13, x - 8, y + 25), fill=color)
        draw.ellipse((x + 8, y + 13, x + 20, y + 25), fill=color)
    elif kind == "meal":
        draw.arc((x - 25, y - 9, x + 25, y + 26), 180, 360, fill=color, width=5)
        draw.line((x - 30, y + 9, x + 30, y + 9), fill=color, width=5)
        draw.line((x, y - 25, x, y - 8), fill=color, width=5)
    elif kind == "hotel":
        draw.rectangle((x - 23, y - 23, x + 23, y + 24), outline=color, width=5)
        draw.rectangle((x - 13, y - 13, x - 3, y - 3), fill=color)
        draw.rectangle((x + 4, y - 13, x + 14, y - 3), fill=color)
        draw.rectangle((x - 6, y + 4, x + 7, y + 24), fill=color)
    elif kind == "shop":
        draw.rectangle((x - 21, y - 13, x + 21, y + 24), outline=color, width=5)
        draw.arc((x - 13, y - 28, x + 13, y + 1), 180, 360, fill=color, width=5)
    else:
        draw.polygon([(x, y - 27), (x + 22, y - 12), (x + 18, y + 17), (x, y + 29), (x - 18, y + 17), (x - 22, y - 12)], outline=color)
        draw.line((x - 11, y, x - 1, y + 10, x + 14, y - 9), fill=color, width=5)


def draw_route(base: Image.Image, box: tuple[int, int, int, int]) -> None:
    x1, y1, x2, y2 = box
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # 抽象地图轮廓，只承担视觉背景，不冒充精确地理地图。
    land = [
        (x1 + 120, y1 + 180), (x1 + 350, y1 + 90), (x1 + 560, y1 + 160),
        (x1 + 760, y1 + 300), (x1 + 810, y1 + 520), (x1 + 650, y1 + 760),
        (x1 + 380, y1 + 850), (x1 + 160, y1 + 700), (x1 + 70, y1 + 420),
    ]
    d.polygon(land, fill=(109, 90, 73, 65))
    nodes = {
        "巴塞罗那": (x1 + 780, y1 + 220),
        "瓦伦西亚": (x1 + 735, y1 + 390),
        "格拉纳达": (x1 + 650, y1 + 640),
        "米哈斯": (x1 + 520, y1 + 700),
        "塞维利亚": (x1 + 400, y1 + 630),
        "里斯本": (x1 + 210, y1 + 560),
        "罗卡角": (x1 + 120, y1 + 520),
        "托莱多": (x1 + 475, y1 + 390),
        "马德里": (x1 + 520, y1 + 300),
    }
    order = ["巴塞罗那", "瓦伦西亚", "格拉纳达", "米哈斯", "塞维利亚", "里斯本", "罗卡角", "托莱多", "马德里"]
    pts = [nodes[name] for name in order]
    d.line(pts, fill=(249, 240, 219, 220), width=7, joint="curve")
    label_offsets = {
        "巴塞罗那": (-128, -40), "瓦伦西亚": (24, -8), "格拉纳达": (22, 20),
        "米哈斯": (-22, 35), "塞维利亚": (-145, 10), "里斯本": (-120, 15),
        "罗卡角": (-95, -55), "托莱多": (-120, -55), "马德里": (-25, -58),
    }
    for name, (x, y) in nodes.items():
        d.ellipse((x - 12, y - 12, x + 12, y + 12), fill=WARM_WHITE, outline=GOLD, width=4)
        ox, oy = label_offsets[name]
        d.text((x + ox, y + oy), name, font=font(30, bold=True), fill=WARM_WHITE)
    d.line((x1 + 630, y1 + 130, x1 + 840, y1 + 40), fill=(255, 255, 255, 180), width=4)
    d.arc((x1 + 650, y1 - 30, x1 + 940, y1 + 190), 190, 330, fill=(255, 255, 255, 180), width=4)
    d.polygon([(x1 + 850, y1 + 22), (x1 + 890, y1 + 7), (x1 + 868, y1 + 40)], fill=WARM_WHITE)
    base.alpha_composite(layer)


def scenic_crop(reference: Image.Image, box: tuple[int, int, int, int], size: tuple[int, int]) -> Image.Image:
    crop = reference.crop(box)
    return cover(crop, size)


def build() -> None:
    hero = Image.open(HERO_PATH).convert("RGB")
    ref = Image.open(REFERENCE_PATH).convert("RGB")

    canvas = Image.new("RGBA", (W, H), (44, 28, 23, 255))
    hero_top = cover(hero, (W, 1990), focus_y=0.62)
    canvas.paste(hero_top, (0, 0))

    # 顶部由透明到深棕的渐变，保证白字在复杂照片上依然清晰。
    grad = Image.new("RGBA", (W, 1500), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(1500):
        alpha = int(18 + 210 * (y / 1499) ** 1.65)
        gd.line((0, y, W, y), fill=(39, 22, 17, alpha))
    canvas.alpha_composite(grad, (0, 490))

    # 下半段用主图模糊延展，保持参考图的统一棕金氛围。
    lower = cover(hero, (W, H - 1880), focus_y=0.55).filter(ImageFilter.GaussianBlur(34))
    lower = Image.blend(lower, Image.new("RGB", lower.size, (49, 34, 29)), 0.52)
    canvas.paste(lower, (0, 1880))
    shade = Image.new("RGBA", (W, H - 1880), (29, 20, 17, 115))
    canvas.alpha_composite(shade, (0, 1880))

    draw = ImageDraw.Draw(canvas)

    # 品牌标识沿用用户提供的模板图。
    logo = ref.crop((58, 0, 174, 205)).resize((140, 247), Image.Resampling.LANCZOS)
    canvas.paste(logo, (48, 18))

    draw_rosette(canvas, (186, 830), "国航直飞", "北京往返")
    draw_rosette(canvas, (894, 830), "含全餐", "一价全含")

    center_text(draw, 980, "惠玩季西葡", font(172, bold=True, kai=True), WARM_WHITE, 5, (84, 47, 27))
    center_text(draw, 1165, "一价全含  ·  无购物  ·  含全餐  ·  西葡12日", font(49, bold=True), GOLD_LIGHT, 2, (58, 35, 27))
    center_text(draw, 1245, "十月的伊比利亚，阳光温柔，正适合慢慢看世界。", font(32), WARM_WHITE)
    center_text(draw, 1290, "从高迪奇想走到罗卡角海风，一次收藏西葡经典。", font(32), WARM_WHITE)

    feature_y = 1420
    feature_xs = [145, 410, 675, 935]
    features = [
        ("plane", "国航北京直飞", "CA845 / CA908"),
        ("hotel", "全程当地四星", "Booking 7.5+"),
        ("meal", "海鲜饭·TAPAS", "葡式蛋挞·六菜一汤"),
        ("landmark", "4大重磅入内", "均含官方导游"),
    ]
    for x, (kind, title, subtitle) in zip(feature_xs, features):
        draw_feature_icon(draw, (x, feature_y), kind)
        draw.text((x, feature_y + 86), title, font=font(30, bold=True), fill=WARM_WHITE, anchor="ma")
        draw.text((x, feature_y + 130), subtitle, font=font(24), fill=(248, 224, 191), anchor="ma")

    rounded_panel(canvas, (55, 1640, 1025, 1995), (51, 32, 26, 208), radius=32, outline=(224, 177, 83, 170), width=3)
    draw = ImageDraw.Draw(canvas)
    draw.text((95, 1690), "十月团期", font=font(38, bold=True), fill=GOLD_LIGHT)
    draw.text((95, 1760), "10月25日", font=font(66, bold=True), fill=WARM_WHITE)
    draw.text((95, 1840), "10月29日", font=font(66, bold=True), fill=WARM_WHITE)
    draw.line((410, 1695, 410, 1940), fill=(210, 164, 93), width=3)
    draw.text((460, 1695), "一价全含", font=font(67, bold=True), fill=GOLD_LIGHT)
    draw.text((460, 1784), "25人成团", font=font(56, bold=True), fill=WARM_WHITE)
    draw.text((460, 1865), "无购物｜含全餐｜重磅景点入内", font=font(29, bold=True), fill=(248, 224, 191))
    # 复用模板中的咨询二维码，不展示旧价格。
    qr = ref.crop((824, 1810, 1018, 2010)).resize((205, 211), Image.Resampling.NEAREST)
    canvas.paste(qr, (805, 1715))
    draw.text((907, 1950), "扫码咨询行程", font=font(24, bold=True), fill=WARM_WHITE, anchor="ma")

    rounded_panel(canvas, (70, 2050, 1010, 2775), (241, 222, 184, 245), radius=40, outline=(255, 241, 209, 180), width=3)
    draw = ImageDraw.Draw(canvas)
    center_text(draw, 2118, "服务标准", font(61, bold=True, kai=True), INK)
    center_text(draw, 2190, "SERVICE STANDARD", font(19), (138, 98, 60))
    service_items = [
        ("people", "人数", "25人成团"),
        ("bus", "用车", "境外旅游巴士"),
        ("meal", "用餐", "全程含餐\n特色美食升级"),
        ("hotel", "酒店", "9晚当地四星\nBooking 7.5+"),
        ("shop", "购物", "全程无购物"),
        ("check", "门票", "行程所列门票\n一价包含"),
    ]
    positions = [(175, 2335), (455, 2335), (175, 2528), (455, 2528), (175, 2700), (455, 2700)]
    for (kind, title, desc), (x, y) in zip(service_items, positions):
        draw_service_icon(draw, (x, y), kind)
        draw.text((x + 57, y - 36), title, font=font(29, bold=True), fill=INK)
        draw.multiline_text((x + 57, y + 6), desc, font=font(22), fill=(88, 61, 45), spacing=7)

    draw.line((720, 2280, 720, 2730), fill=(174, 135, 83), width=2)
    draw.text((855, 2355), "精选体验", font=font(34, bold=True), fill=BURGUNDY, anchor="ma")
    highlights = ["圣家族教堂", "奎尔公园", "阿尔罕布拉宫", "马德里皇宫"]
    for i, item in enumerate(highlights):
        yy = 2420 + i * 72
        draw.ellipse((752, yy - 8, 768, yy + 8), fill=RED)
        draw.text((782, yy), item, font=font(25, bold=True), fill=INK, anchor="lm")

    # 路线区
    draw.text((80, 2870), "12日西葡经典环线", font=font(58, bold=True, kai=True), fill=GOLD_LIGHT)
    draw.text((80, 2945), "BARCELONA · LISBON · MADRID", font=font(23), fill=(224, 201, 170))
    draw_route(canvas, (70, 3010, 1010, 3920))

    rounded_panel(canvas, (70, 3890, 1010, 4565), (32, 24, 22, 192), radius=34, outline=(227, 180, 98, 120), width=2)
    draw = ImageDraw.Draw(canvas)
    draw.text((112, 3940), "行程速览", font=font(45, bold=True), fill=GOLD_LIGHT)
    left_days = [
        "D01  北京集合",
        "D02  北京—巴塞罗那｜圣家族·奎尔公园",
        "D03  巴塞罗那｜米拉·巴特罗建筑外观",
        "D04  巴塞罗那—瓦伦西亚",
        "D05  瓦伦西亚—格拉纳达｜阿尔罕布拉宫",
        "D06  格拉纳达—米哈斯—塞维利亚",
    ]
    right_days = [
        "D07  塞维利亚—里斯本",
        "D08  里斯本—罗卡角—边境小镇",
        "D09  托莱多—马德里",
        "D10  马德里｜皇宫入内·城市漫游",
        "D11  马德里—北京",
        "D12  抵达北京",
    ]
    for i, line in enumerate(left_days):
        draw_wrapped(draw, (112, 4025 + i * 80), line, font(23, bold=i in (1, 4)), WARM_WHITE, 390, line_gap=5, max_lines=2)
    for i, line in enumerate(right_days):
        draw_wrapped(draw, (560, 4025 + i * 80), line, font(23, bold=i in (1, 3)), WARM_WHITE, 390, line_gap=5, max_lines=2)
    center_text(draw, 4510, "行程顺序可能因预约、交通及开放情况合理调整，以最终出团通知为准", font(22), (220, 202, 180))

    # 卖点文字区
    sections = [
        ("【高迪奇想双入内】", "圣家族教堂（入内·含官导）＋奎尔公园（入内·含官导）｜外观米拉之家、巴特罗公寓，完整感受巴塞罗那建筑奇想。"),
        ("【双宫重磅含官导】", "阿尔罕布拉宫（入内·含官导）＋马德里皇宫（入内·含官导），一次读懂摩尔文明与西班牙皇室艺术。"),
        ("【双国风光全览】", "罗卡角“大地尽头”＋米哈斯白色小镇＋塞维利亚西班牙广场＋里斯本贝伦塔＋托莱多世界遗产古城。"),
        ("【食宿全面升级】", "9晚当地四星酒店（Booking评分7.5以上）｜全程含餐｜西班牙海鲜饭、TAPAS、葡式蛋挞与中式六菜一汤。"),
    ]
    y = 4645
    for title, detail in sections:
        draw.text((75, y), title, font=font(34, bold=True), fill=GOLD_LIGHT)
        y = draw_wrapped(draw, (75, y + 52), detail, font(28), WARM_WHITE, 930, line_gap=13, max_lines=2) + 24

    # 底部四张景点图沿用用户模板素材，重新裁切、加圆角和描边。
    photo_specs = [
        ((64, 3995, 640, 4295), (70, 5280, 640, 5500)),
        ((656, 3995, 1018, 4295), (660, 5280, 1010, 5500)),
        ((64, 4310, 426, 4618), (70, 5520, 430, 5710)),
        ((442, 4310, 1018, 4618), (450, 5520, 1010, 5710)),
    ]
    for src_box, dst_box in photo_specs:
        x1, y1, x2, y2 = dst_box
        photo = scenic_crop(ref, src_box, (x2 - x1, y2 - y1)).convert("RGBA")
        mask = Image.new("L", photo.size, 0)
        md = ImageDraw.Draw(mask)
        md.rounded_rectangle((0, 0, photo.width - 1, photo.height - 1), radius=28, fill=255)
        canvas.paste(photo, (x1, y1), mask)
        draw.rounded_rectangle(dst_box, radius=28, outline=(255, 239, 207), width=3)

    draw.text((1008, 5730), "U329984", font=font(24), fill=(236, 218, 194), anchor="ra")
    canvas.convert("RGB").save(OUTPUT_PATH, quality=96, subsampling=0)
    print(OUTPUT_PATH)


if __name__ == "__main__":
    build()
