from __future__ import annotations

import pytest
from docx import Document

from travel_poster_video.document_reader import read_itinerary


def test_read_direct_text():
    assert read_itinerary("第一天 北京出发") == "第一天 北京出发"


def test_read_utf8_txt(tmp_path):
    path = tmp_path / "行程.txt"
    path.write_text("德国十三天", encoding="utf-8")

    assert read_itinerary(path) == "德国十三天"


def test_read_gb18030_txt(tmp_path):
    path = tmp_path / "老行程.txt"
    path.write_bytes("荷兰风车村".encode("gb18030"))

    assert read_itinerary(path) == "荷兰风车村"


def test_read_docx_paragraphs_and_tables(tmp_path):
    path = tmp_path / "行程.docx"
    document = Document()
    document.add_paragraph("第一天：北京出发")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "第二天"
    table.cell(0, 1).text = "游览海德堡"
    document.save(path)

    content = read_itinerary(path)

    assert "第一天：北京出发" in content
    assert "第二天" in content
    assert "游览海德堡" in content


def test_rejects_legacy_doc(tmp_path):
    path = tmp_path / "旧行程.doc"
    path.write_bytes(b"not-a-real-doc")

    with pytest.raises(ValueError, match="docx"):
        read_itinerary(path)


def test_rejects_missing_path_object(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_itinerary(tmp_path / "不存在.txt")
