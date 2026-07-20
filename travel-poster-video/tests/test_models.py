from __future__ import annotations

import pytest
from pydantic import ValidationError

from travel_poster_video.models import ItineraryData


def test_valid_itinerary_parses(valid_payload):
    itinerary = ItineraryData.model_validate(valid_payload)

    assert itinerary.top_title == "西班牙＋葡萄牙"
    assert itinerary.section_1.title == "高迪美学与大国历史"


def test_itinerary_requires_at_least_three_selling_points(valid_payload):
    valid_payload["left_selling_points"] = ["仅一条"]

    with pytest.raises(ValidationError):
        ItineraryData.model_validate(valid_payload)


def test_itinerary_rejects_missing_section(valid_payload):
    valid_payload.pop("section_3")

    with pytest.raises(ValidationError):
        ItineraryData.model_validate(valid_payload)


def test_itinerary_strips_text_and_rejects_blank(valid_payload):
    valid_payload["top_title"] = "  德国＋荷兰  "
    itinerary = ItineraryData.model_validate(valid_payload)
    assert itinerary.top_title == "德国＋荷兰"

    valid_payload["top_title"] = "   "
    with pytest.raises(ValidationError):
        ItineraryData.model_validate(valid_payload)
