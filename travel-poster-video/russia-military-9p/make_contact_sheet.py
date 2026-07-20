from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
CANDIDATES = ROOT / "candidates"
OUTPUT = ROOT / "preview_contact_sheet.jpg"
FONT = r"C:\Windows\Fonts\msyh.ttc"

ROWS = [
    ("SHOT 01", "俄罗斯还能这样玩？", "matched", "01A.jpg", "01B.jpg", "坦克顶部视角 / 雪地坦克动态"),
    ("SHOT 02", "射击＋乘坐坦克", "matched", "02A.jpg", "02B.jpg", "俄罗斯合法场地 AK 射击体验"),
    ("SHOT 03", "莫斯科＋圣彼得堡", "matched", "03A.jpg", "03B.jpg", "红场 / 圣瓦西里大教堂"),
    ("SHOT 04", "双首都深度游", "matched", "04A.jpg", "04B.jpg", "叶卡捷琳娜宫"),
    ("SHOT 05", "库宾卡军事线", "matched", "05A.jpg", "05B.jpg", "坦克展厅 / 游客登车互动"),
    ("SHOT 06", "武装力量主教堂", "matched", "06A.jpg", "06B.jpg", "武装力量主教堂"),
    ("SHOT 07", "军事基地射击体验", "matched", "07A.jpg", "07B.jpg", "现场射击 / 装备体验"),
    ("SHOT 08", "亲自乘坐坦克", "matched", "08A.jpg", "08B.jpg", "游客登坦克 / 进入座舱"),
    ("SHOT 09", "7晚9日双首都", "matched", "09A.jpg", "09B.jpg", "圣彼得堡 / 涅瓦河"),
    ("SHOT 10", "9人VIP小团", "matched", "10A.jpg", "10B.jpg", "按确认使用莫斯科五星酒店房间"),
    ("SHOT 11", "评论：俄罗斯9日", "matched", "11A.jpg", "11B.jpg", "圣瓦西里大教堂稳定画面"),
]


def main() -> None:
    font_title = ImageFont.truetype(FONT, 34)
    font_main = ImageFont.truetype(FONT, 25)
    font_small = ImageFont.truetype(FONT, 20)
    width, left, tile_width, tile_height, gap, row_height = 1540, 330, 560, 270, 30, 340
    height = 150 + row_height * len(ROWS)
    canvas = Image.new("RGB", (width, height), "#10151d")
    draw = ImageDraw.Draw(canvas)
    draw.text((45, 35), "俄罗斯双首都军事体验｜素材候选联系表", font=font_title, fill="white")
    draw.text((45, 82), "绿色＝准确匹配  黄色＝仅候选、暂不采用  红色＝缺失，不以其他画面替代", font=font_small, fill="#d6dce4")
    colors = {"matched": "#12824e", "partial": "#b7791f", "missing": "#be3f3f"}

    for index, (shot, big_text, status, candidate_a, candidate_b, note) in enumerate(ROWS):
        y = 130 + index * row_height
        color = colors[status]
        draw.rounded_rectangle((25, y + 5, 305, y + 315), radius=18, fill="#1d2631", outline=color, width=5)
        draw.text((47, y + 37), shot, font=font_main, fill=color)
        draw.multiline_text((47, y + 86), big_text, font=font_main, fill="white", spacing=7)
        draw.multiline_text((47, y + 175), note, font=font_small, fill="#d8dee9", spacing=5)

        for column, filename in enumerate((candidate_a, candidate_b)):
            x = left + column * (tile_width + gap)
            draw.rounded_rectangle((x, y + 5, x + tile_width, y + 315), radius=12, fill="#05070a", outline=color, width=3)
            label = "候选 A" if column == 0 else "候选 B"
            if filename:
                image = Image.open(CANDIDATES / filename).convert("RGB")
                image.thumbnail((tile_width - 12, tile_height - 12), Image.Resampling.LANCZOS)
                canvas.paste(image, (x + (tile_width - image.width) // 2, y + 34 + (tile_height - image.height) // 2))
                draw.text((x + 16, y + 282), label, font=font_small, fill="white")
            else:
                draw.multiline_text((x + 45, y + 118), "素材缺失\n不使用替代画面", font=font_main, fill="#ffd7d7", spacing=10)
                draw.text((x + 16, y + 282), label, font=font_small, fill="#ffd7d7")

    canvas.save(OUTPUT, quality=92)


if __name__ == "__main__":
    main()
