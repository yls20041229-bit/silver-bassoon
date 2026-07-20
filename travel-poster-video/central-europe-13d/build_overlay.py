from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
OVERLAY_OUT = ROOT / "中欧三国风华_视频前景模板.png"
PREVIEW_OUT = ROOT / "中欧三国风华_模板预览.png"

W, H = 1080, 1920
FONT_REGULAR = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

YELLOW = (255, 216, 20, 255)
WHITE = (250, 250, 248, 255)
INK = (23, 23, 23, 255)
DARK = (20, 21, 26, 250)
BOTTOM_DARK = (49, 38, 32, 252)
GOLD = (198, 153, 27, 247)
GREEN = (34, 142, 77, 255)
RED = (198, 52, 40, 255)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size)


def fit_font(draw: ImageDraw.ImageDraw, text: str, width: int, start: int, minimum: int) -> ImageFont.FreeTypeFont:
    for size in range(start, minimum - 1, -2):
        candidate = font(size, True)
        box = draw.textbbox((0, 0), text, font=candidate)
        if box[2] - box[0] <= width:
            return candidate
    return font(minimum, True)


def centered(draw: ImageDraw.ImageDraw, y: int, text: str, fnt: ImageFont.FreeTypeFont, fill, stroke=0, stroke_fill=(0, 0, 0, 255)) -> None:
    draw.text(
        (W // 2, y), text, font=fnt, fill=fill, anchor="ma",
        stroke_width=stroke, stroke_fill=stroke_fill,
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


def badge(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str, size: int = 34) -> None:
    draw.rounded_rectangle(box, radius=14, fill=GREEN, outline=(235, 190, 45, 255), width=3)
    x1, y1, x2, y2 = box
    draw.text(
        ((x1 + x2) // 2, (y1 + y2) // 2), text,
        font=font(size, True), fill=WHITE, anchor="mm",
        stroke_width=2, stroke_fill=(18, 72, 40, 255),
    )


def section(draw: ImageDraw.ImageDraw, y: int, title: str, detail: str) -> int:
    draw.text((56, y), title, font=font(32, True), fill=RED, stroke_width=4, stroke_fill=WHITE)
    body = font(22, True)
    lines = wrap(draw, detail, body, 965)[:2]
    for i, line in enumerate(lines):
        draw.text((58, y + 52 + i * 35), line, font=body, fill=INK)
    return y + 52 + len(lines) * 35 + 15


def build_overlay() -> Image.Image:
    image = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # 固定顶栏与底栏；中部完全镂空，供风景视频播放。
    draw.rectangle((0, 0, W, 400), fill=DARK)
    draw.rectangle((0, 1775, W, H), fill=BOTTOM_DARK)

    # 细斜线作为视频窗口纹理，不遮挡主体。
    for x in range(-420, 1320, 82):
        draw.line((x, 400, x - 305, 1420), fill=(255, 255, 255, 145), width=2)

    title = "中欧三国风华"
    centered(draw, 68, title, fit_font(draw, title, 930, 96, 70), YELLOW, 10)
    centered(draw, 186, "德国＋奥地利＋捷克13天", font(37, True), (241, 211, 128, 255), 2)

    draw.rectangle((70, 245, 1010, 390), fill=(248, 248, 248, 255))
    centered(draw, 270, "布拉格 · 维也纳 · 萨尔茨堡 · 哈尔施塔特", font(29, True), INK)
    centered(draw, 323, "慕尼黑 · 德累斯顿 · 海德堡 · 科隆", font(29, True), INK)

    badge(draw, (145, 420, 390, 502), "海南航空直飞", 32)
    badge(draw, (405, 420, 590, 502), "无购物", 36)
    badge(draw, (605, 420, 835, 502), "一价全含", 34)

    draw.text(
        (70, 560), "出发团期：7月14/28日", font=font(43, True), fill=RED,
        stroke_width=5, stroke_fill=WHITE,
    )
    draw.text(
        (72, 625), "8月6日｜9月22日｜10月11日", font=font(35, True), fill=WHITE,
        stroke_width=3, stroke_fill=(77, 35, 29, 230),
    )
    draw.text(
        (980, 548), "13天", font=font(91, True), fill=YELLOW, anchor="ra",
        stroke_width=10, stroke_fill=(0, 0, 0, 255),
    )

    advantages = [
        "北京往返直飞｜海南航空国际航班",
        "全程四星酒店｜Booking评分≥7.5",
        "全程含餐｜7菜1汤＋4次特色餐",
    ]
    for i, text in enumerate(advantages):
        draw.text(
            (78, 875 + i * 72), text, font=font(39, True), fill=WHITE,
            stroke_width=3, stroke_fill=(0, 0, 0, 235),
        )

    draw.rectangle((0, 1110, W, 1775), fill=GOLD)
    draw.rectangle((0, 1105, W, 1111), fill=(247, 195, 31, 255))

    y = 1145
    y = section(
        draw, y, "皇家建筑巡礼",
        "布拉格城堡（入内）｜维也纳金色大厅（入内）｜美泉宫（入内）｜茨温格宫（入内）｜宁芬堡宫（入内）",
    )
    y = section(
        draw, y, "世界遗产漫游",
        "哈尔施塔特湖区｜瓦豪河谷｜克鲁姆洛夫童话小镇｜莱茵河谷｜罗腾堡古城",
    )
    y = section(
        draw, y, "臻选体验升级",
        "伏尔塔瓦河游船｜莱茵河游船｜维也纳皇家马车｜皮尔森啤酒厂品鉴｜哈尔施塔特盐矿探秘",
    )
    section(
        draw, y, "食宿交通全面升级",
        "45座舒适大巴｜空座率近50%｜司机导游服务费已含｜境外无自费",
    )
    return image


def build_preview(overlay: Image.Image) -> Image.Image:
    preview = Image.new("RGBA", (W, H), (27, 26, 27, 255))
    d = ImageDraw.Draw(preview)
    for y in range(400, 1775):
        shade = 31 + int((y - 400) / 1375 * 13)
        d.line((0, y, W, y), fill=(shade, shade - 2, shade - 4, 255))
    preview.alpha_composite(overlay)
    return preview.convert("RGB")


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    overlay = build_overlay()
    overlay.save(OVERLAY_OUT)
    build_preview(overlay).save(PREVIEW_OUT, quality=96)
    print(OVERLAY_OUT)
    print(PREVIEW_OUT)


if __name__ == "__main__":
    main()
