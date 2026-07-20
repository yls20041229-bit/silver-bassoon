"""读取直接文本、TXT 和 DOCX 行程文档。"""

from __future__ import annotations

from pathlib import Path

from docx import Document


def _read_txt(path: Path) -> str:
    raw = path.read_bytes()
    errors: list[str] = []
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return raw.decode(encoding).strip()
        except UnicodeDecodeError as exc:
            errors.append(f"{encoding}: {exc}")
    raise ValueError(f"无法识别文本文件编码：{path}。尝试结果：{'；'.join(errors)}")


def _read_docx(path: Path) -> str:
    document = Document(path)
    lines = [paragraph.text.strip() for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                lines.append(" | ".join(cells))
    content = "\n".join(line for line in lines if line).strip()
    if not content:
        raise ValueError(f"Word 文档中没有可读取的文字：{path}")
    return content


def read_itinerary(source: str | Path) -> str:
    """读取行程来源。

    `Path` 始终按文件处理；字符串若恰好对应一个现有文件也按文件处理，
    否则视为直接输入的行程正文。
    """

    if isinstance(source, Path):
        path = source.expanduser()
        if not path.is_file():
            raise FileNotFoundError(f"行程文件不存在：{path}")
    else:
        candidate = Path(source).expanduser()
        if not candidate.is_file():
            text = source.strip()
            if not text:
                raise ValueError("行程文本不能为空")
            return text
        path = candidate

    suffix = path.suffix.lower()
    if suffix == ".txt":
        return _read_txt(path)
    if suffix == ".docx":
        return _read_docx(path)
    if suffix == ".doc":
        raise ValueError("暂不支持旧版 .doc，请先另存为 .docx 后重试")
    raise ValueError(f"不支持的行程文件格式：{suffix or '无扩展名'}；仅支持 .txt 和 .docx")
