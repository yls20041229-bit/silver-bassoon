"""中文字体发现与验证。"""

from __future__ import annotations

import os
from pathlib import Path

from PIL import ImageFont


WINDOWS_FONT_CANDIDATES = (
    "msyhbd.ttc",  # 微软雅黑粗体
    "msyh.ttc",  # 微软雅黑
    "simhei.ttf",  # 黑体
    "simsun.ttc",  # 宋体
)


def _can_render_chinese(path: Path) -> bool:
    try:
        font = ImageFont.truetype(str(path), 40)
        bbox = font.getbbox("中国旅行")
        return bbox[2] > bbox[0] and bbox[3] > bbox[1]
    except (OSError, ValueError):
        return False


def find_chinese_font(explicit_path: str | Path | None = None) -> Path:
    """寻找可用中文字体；显式路径无效时不静默回退。"""

    if explicit_path is not None:
        path = Path(explicit_path).expanduser().resolve()
        if not path.is_file() or not _can_render_chinese(path):
            raise FileNotFoundError(f"指定的中文字体不可用：{path}")
        return path

    windows_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    candidates = [windows_dir / name for name in WINDOWS_FONT_CANDIDATES]
    for path in candidates:
        if path.is_file() and _can_render_chinese(path):
            return path.resolve()

    searched = "、".join(str(path) for path in candidates)
    raise FileNotFoundError(f"未找到可渲染中文的字体。已检查：{searched}")
