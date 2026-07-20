"""行程结构化数据模型。

模型是三个业务模块之间的稳定接口：大语言模型输出、海报绘制和命令行
都只依赖这里定义的字段，避免下游接收到缺字段或空文字。
"""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Section(BaseModel):
    """海报底部的一个行程板块。"""

    model_config = ConfigDict(extra="forbid")

    title: NonEmptyText
    detail: NonEmptyText


class ItineraryData(BaseModel):
    """经过提炼、可直接用于海报排版的行程数据。"""

    model_config = ConfigDict(extra="forbid")

    top_title: NonEmptyText
    sub_title: NonEmptyText
    tags: NonEmptyText
    duration: NonEmptyText
    left_selling_points: list[NonEmptyText] = Field(min_length=3, max_length=5)
    section_1: Section
    section_2: Section
    section_3: Section
    section_4: Section | None = None
