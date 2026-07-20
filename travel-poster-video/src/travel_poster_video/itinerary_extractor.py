"""使用 OpenAI 兼容的大语言模型提炼旅行行程。"""

from __future__ import annotations

import json
import os
import re
from typing import Protocol

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import ValidationError

from .models import ItineraryData


SYSTEM_PROMPT = """你是一名严谨的旅行产品编辑。请把用户提供的行程提炼成固定结构的海报文案。
必须遵守：
1. 只输出一个 JSON 对象，不要 Markdown、解释或前后缀。
2. 不得编造原行程中不存在的航班、日期、酒店、餐食、价格、人数或入内项目。
3. top_title 不超过 14 个汉字；sub_title 不超过 28 个汉字；tags 不超过 28 个汉字；duration 不超过 20 个汉字。
4. left_selling_points 输出 3 至 5 条，每条不超过 14 个汉字。
5. 三个 section 的 title 每条不超过 14 个汉字，detail 每条不超过 70 个汉字。
6. 信息不足时使用保守概括，不使用无法从原文验证的承诺。

JSON 结构必须严格为：
{
  "top_title": "主标题",
  "sub_title": "副标题",
  "tags": "标签文字",
  "duration": "班期与天数",
  "left_selling_points": ["卖点1", "卖点2", "卖点3"],
  "section_1": {"title": "板块一标题", "detail": "板块一详情"},
  "section_2": {"title": "板块二标题", "detail": "板块二详情"},
  "section_3": {"title": "板块三标题", "detail": "板块三详情"}
}。"""


class CompletionClient(Protocol):
    """可替换的模型客户端接口，便于测试和后续扩展 Claude。"""

    def complete(self, system_prompt: str, user_prompt: str) -> str: ...


class ExtractionError(RuntimeError):
    """模型连续返回不合规内容。"""


class OpenAICompatibleClient:
    """同时兼容 OpenAI 与 DeepSeek 的 Chat Completions 客户端。"""

    def __init__(self, api_key: str, model: str, base_url: str | None = None):
        self.model = model
        self.client = OpenAI(api_key=api_key, base_url=base_url or None)

    @classmethod
    def from_env(cls) -> "OpenAICompatibleClient":
        load_dotenv()
        api_key = os.getenv("LLM_API_KEY", "").strip()
        if not api_key:
            raise ValueError("缺少 LLM_API_KEY，请在 .env 或环境变量中配置模型密钥")
        model = os.getenv("LLM_MODEL", "gpt-4.1-mini").strip()
        base_url = os.getenv("LLM_BASE_URL", "").strip() or None
        return cls(api_key=api_key, model=model, base_url=base_url)

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=0.1,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        content = response.choices[0].message.content
        if not content:
            raise ExtractionError("模型返回了空内容")
        return content


def _extract_json_text(response: str) -> str:
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", response, flags=re.I | re.S)
    if fenced:
        return fenced.group(1)
    start = response.find("{")
    end = response.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("响应中没有 JSON 对象")
    return response[start : end + 1]


def parse_itinerary_response(response: str) -> ItineraryData:
    """从可能带代码块的模型响应中提取并校验行程 JSON。"""

    json_text = _extract_json_text(response)
    payload = json.loads(json_text)
    return ItineraryData.model_validate(payload)


def extract_itinerary(
    itinerary_text: str,
    *,
    client: CompletionClient | None = None,
    max_attempts: int = 3,
) -> ItineraryData:
    """提炼行程；模型输出不合规时携带错误信息重试。"""

    text = itinerary_text.strip()
    if not text:
        raise ValueError("行程正文不能为空")
    if max_attempts < 1:
        raise ValueError("max_attempts 必须至少为 1")

    active_client = client or OpenAICompatibleClient.from_env()
    feedback = ""
    last_error = "未知错误"
    for attempt in range(1, max_attempts + 1):
        user_prompt = f"请提炼以下行程：\n\n{text}"
        if feedback:
            user_prompt += f"\n\n上一次输出不合规，请修正后只返回完整 JSON。错误：{feedback}"
        try:
            response = active_client.complete(SYSTEM_PROMPT, user_prompt)
            return parse_itinerary_response(response)
        except (ValueError, TypeError, json.JSONDecodeError, ValidationError) as exc:
            last_error = str(exc)
            feedback = last_error

    raise ExtractionError(f"模型连续 {max_attempts} 次未返回合规行程 JSON。最后错误：{last_error}")
