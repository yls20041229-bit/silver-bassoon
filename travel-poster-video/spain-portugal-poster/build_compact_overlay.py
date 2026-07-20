from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
OVERLAY_OUT = ROOT / "西葡12日_镂空视频前景模板.png"
PREVIEW_OUT = ROOT / "西葡12日_模板预览.png"

W, H = 1080, 1920
FONT_REGULAR = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

YELLOW = (255, 215, 25, 255)
WHITE = (248, 248, 246, 255)
INK = (25, 25, 25, 255)
DARK = (21, 22, 27, 248)
BOTTOM_DARK = (50, 39, 33, 250)
GOLD = (198, 151, 25, 246)
GREEN = (34, 142, 77, 255)
RED = (202, 51, 40, 255)


def f(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size)


def fit_font(draw: ImageDraw.ImageDraw, text: str, max_width: int, start: int, minimum: int = 34) -> ImageFont.FreeTypeFont:
    size = start
    while size > minimum:
        candidate = f(size, True)
        box = draw.textbbox((0, 0), text, font=candidate, stroke_width=0)
        if box[2] - box[0] <= max_width:
            return candidate
        size -= 2
    return f(minimum, True)


def centered(
    draw: ImageDraw.ImageDraw,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill,
    stroke_width: int = 0,
    stroke_fill=(0, 0, 0, 255),
) -> None:
    draw.text(
        (W // 2, y), text, font=font, fill=fill, anchor="ma",
        stroke_width=stroke_width, stroke_fill=stroke_fill,
    )


def wrap_by_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for ch in text:
        test = current + ch
        box = draw.textbbox((0, 0), test, font=font)
        if current and box[2] - box[0] > width:
            lines.append(current)
            current = ch
        else:
            current = test
    if current:
        lines.append(current)
    return lines


def badge(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str) -> None:
    draw.rounded_rectangle(box, radius=14, fill=GREEN, outline=(235, 189, 45, 255), width=3)
    x1, y1, x2, y2 = box
    draw.text(
        ((x1 + x2) // 2, (y1 + y2) // 2 + 1), text,
        font=f(38, True), fill=WHITE, anchor="mm", stroke_width=2, stroke_fill=(20, 75, 43, 255),
    )


def section(draw: ImageDraw.ImageDraw, y: int, title: str, detail: str) -> int:
    draw.text((58, y), title, font=f(35, True), fill=RED, stroke_width=4, stroke_fill=WHITE)
    body_font = f(25, True)
    lines = wrap_by_width(draw, detail, body_font, 960)
    line_h = 38
    for i, line in enumerate(lines[:2]):
        draw.text((60, y + 56 + i * line_h), line, font=body_font, fill=INK)
    return y + 56 + len(lines[:2]) * line_h + 18


def build_overlay() -> Image.Image:
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # 顶部固定信息区；中间不铺底色，以便直接露出背景视频。
    draw.rectangle((0, 0, W, 400), fill=DARK)
    draw.rectangle((0, 1772, W, H), fill=BOTTOM_DARK)

    # 参考图的细斜线纹理，全部保持低透明度，不抢背景画面。
    for x in range(-420, 1240, 80):
        draw.line((x, 400, x - 315, 1420), fill=(255, 255, 255, 150), width=2)

    # 顶部主标题。
    title = "西班牙+葡萄牙"
    title_font = fit_font(draw, title, 930, 94, 62)
    centered(draw, 96, title, title_font, YELLOW, stroke_width=10, stroke_fill=(0, 0, 0, 255))

    # 城市副标题白色条。
    draw.rectangle((70, 248, 1010, 372), fill=(248, 248, 248, 255))
    line1 = "巴塞罗那 · 瓦伦西亚 · 格拉纳达 · 塞维利亚"
    line2 = "里斯本 · 罗卡角 · 托莱多 · 马德里"
    centered(draw, 274, line1, f(31, True), INK)
    centered(draw, 325, line2, f(31, True), INK)

    # 三个绿色标签。
    badge(draw, (210, 421, 390, 503), "国航直飞")
    badge(draw, (400, 421, 590, 503), "无购物")
    badge(draw, (600, 421, 790, 503), "含全餐")

    # 团期与天数；均放入视频号安全区。
    draw.text(
        (72, 566), "出发团期：10月25/29日", font=f(50, True), fill=RED,
        stroke_width=5, stroke_fill=WHITE,
    )
    draw.text(
        (972, 542), "12天", font=f(91, True), fill=YELLOW, anchor="ra",
        stroke_width=10, stroke_fill=(0, 0, 0, 255),
    )

    # 中部仅保留左侧三条卖点，右侧留出视频号按钮安全区。
    selling_points = [
        "国航北京往返直飞",
        "海鲜饭+TAPAS+葡式蛋挞",
        "全程四星+Booking评分7.5+",
    ]
    for i, text in enumerate(selling_points):
        draw.text(
            (80, 890 + i * 72), text, font=f(43, True), fill=WHITE,
            stroke_width=2, stroke_fill=(0, 0, 0, 220),
        )

    # 底部金色内容区。
    draw.rectangle((0, 1105, W, 1772), fill=GOLD)
    draw.rectangle((0, 1105, W, 1110), fill=(247, 193, 31, 255))

    y = 1150
    y = section(
        draw, y, "高迪建筑双入内",
        "圣家族教堂（入内含官导）｜奎尔公园（入内含官导）｜米拉之家｜巴特罗公寓",
    )
    y = section(
        draw, y, "双宫重磅含官导",
        "阿尔罕布拉宫（入内含官导）｜马德里皇宫（入内含官导）｜深度对话西班牙文明",
    )
    y = section(
        draw, y, "双国精华全览",
        "罗卡角｜米哈斯白色小镇｜塞维利亚西班牙广场｜里斯本贝伦塔｜托莱多古城",
    )
    section(
        draw, y, "食宿交通全面升级",
        "国航北京往返直飞｜9晚当地四星｜全程含餐｜西班牙海鲜饭/TAPAS/葡式蛋挞",
    )

    return overlay


def build_preview(overlay: Image.Image) -> Image.Image:
    # 预览图使用深色底，实际视频合成请使用透明 overlay PNG。
    preview = Image.new("RGBA", (W, H), (25, 24, 25, 255))
    pd = ImageDraw.Draw(preview)
    for y in range(400, 1772):
        shade = int(31 + (y - 400) / 1372 * 14)
        pd.line((0, y, W, y), fill=(shade, shade - 2, shade - 3, 255))
    preview.alpha_composite(overlay)
    return preview.convert("RGB")


def main() -> None:
    overlay = build_overlay()
    overlay.save(OVERLAY_OUT)
    build_preview(overlay).save(PREVIEW_OUT, quality=96)
    print(OVERLAY_OUT)
    print(PREVIEW_OUT)


if __name__ == "__main__":
    main()
