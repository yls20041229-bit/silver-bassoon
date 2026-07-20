from __future__ import annotations

import json

import pytest

from travel_poster_video.itinerary_extractor import (
    ExtractionError,
    extract_itinerary,
    parse_itinerary_response,
)


class FakeClient:
    def __init__(self, responses: list[str]):
        self.responses = responses
        self.calls: list[tuple[str, str]] = []

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        self.calls.append((system_prompt, user_prompt))
        return self.responses.pop(0)


def test_parses_json_from_markdown_fence(valid_payload):
    response = "模型说明\n```json\n" + json.dumps(valid_payload, ensure_ascii=False) + "\n```"

    result = parse_itinerary_response(response)

    assert result.top_title == valid_payload["top_title"]


def test_extract_retries_invalid_response(valid_payload):
    client = FakeClient([
        "不是 JSON",
        json.dumps(valid_payload, ensure_ascii=False),
    ])

    result = extract_itinerary("完整行程正文", client=client, max_attempts=3)

    assert result.duration == valid_payload["duration"]
    assert len(client.calls) == 2
    assert "上一次输出不合规" in client.calls[1][1]


def test_extract_stops_after_max_attempts():
    client = FakeClient(["错误一", "错误二", "错误三"])

    with pytest.raises(ExtractionError, match="3 次"):
        extract_itinerary("行程正文", client=client, max_attempts=3)

    assert len(client.calls) == 3


def test_system_prompt_forbids_invention(valid_payload):
    client = FakeClient([json.dumps(valid_payload, ensure_ascii=False)])

    extract_itinerary("行程正文", client=client)

    system_prompt, _ = client.calls[0]
    assert "不得编造" in system_prompt
    assert "只输出" in system_prompt
