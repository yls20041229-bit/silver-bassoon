from __future__ import annotations

import pytest


@pytest.fixture
def valid_payload() -> dict:
    return {
        "top_title": "西班牙＋葡萄牙",
        "sub_title": "西班牙、葡萄牙、直布罗陀深度游",
        "tags": "国航直飞 全国联运 25人VIP团",
        "duration": "7-11月(含国庆) 16天",
        "left_selling_points": [
            "大城市3城连住",
            "6大当地特色餐",
            "全程四五星酒店",
        ],
        "section_1": {
            "title": "高迪美学与大国历史",
            "detail": "圣家族大教堂（含官导）及马德里皇宫入内参观",
        },
        "section_2": {
            "title": "两栖奇观与大航海时代",
            "detail": "阿尔罕布拉宫入内，深度游览里斯本老城",
        },
        "section_3": {
            "title": "深度体验与舒适保障",
            "detail": "特色餐食与舒适酒店，行程节奏合理",
        },
    }

