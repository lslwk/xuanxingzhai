"""牌阵定义：牌位、含义与适用场景。"""

from __future__ import annotations

from typing import Any

SPREADS: list[dict[str, Any]] = [
    {
        "code": "single",
        "name_cn": "单张指引",
        "description": "快速获得一个当下最需要留意的主题。",
        "topic": "general",
        "positions": [{"index": 0, "name": "核心指引", "meaning": "当前最值得关注的方向"}],
    },
    {
        "code": "three",
        "name_cn": "三张牌阵",
        "description": "过去、现在、未来的时间线视角。",
        "topic": "general",
        "positions": [
            {"index": 0, "name": "过去", "meaning": "已经形成的背景"},
            {"index": 1, "name": "现在", "meaning": "当下的核心状态"},
            {"index": 2, "name": "未来", "meaning": "可能的发展方向"},
        ],
    },
    {
        "code": "love",
        "name_cn": "爱情关系牌阵",
        "description": "五张牌看双方状态、关系动力与建议。",
        "topic": "love",
        "positions": [
            {"index": 0, "name": "自己", "meaning": "你在此关系中的状态"},
            {"index": 1, "name": "对方", "meaning": "对方的状态与位置"},
            {"index": 2, "name": "关系现状", "meaning": "两人之间的动力"},
            {"index": 3, "name": "阻碍", "meaning": "需要面对的课题"},
            {"index": 4, "name": "建议", "meaning": "可以考虑的行动"},
        ],
    },
    {
        "code": "career",
        "name_cn": "事业发展牌阵",
        "description": "四张牌看现状、优势、挑战和建议。",
        "topic": "career",
        "positions": [
            {"index": 0, "name": "现状", "meaning": "当前事业所处阶段"},
            {"index": 1, "name": "优势", "meaning": "可动用的资源与能力"},
            {"index": 2, "name": "挑战", "meaning": "需要处理的限制"},
            {"index": 3, "name": "建议", "meaning": "务实的下一步"},
        ],
    },
    {
        "code": "celtic_cross",
        "name_cn": "凯尔特十字",
        "description": "十张牌的全面分析，适合复杂议题。",
        "topic": "general",
        "positions": [
            {"index": 0, "name": "核心", "meaning": "问题的中心"},
            {"index": 1, "name": "阻碍", "meaning": "横亘在面前的力量"},
            {"index": 2, "name": "意识", "meaning": "你已知的部分"},
            {"index": 3, "name": "潜意识", "meaning": "未被察觉的因素"},
            {"index": 4, "name": "过去", "meaning": "正在消退的影响"},
            {"index": 5, "name": "未来", "meaning": "即将浮现的趋势"},
            {"index": 6, "name": "自我", "meaning": "你在此刻的位置"},
            {"index": 7, "name": "环境", "meaning": "外部条件"},
            {"index": 8, "name": "希望与恐惧", "meaning": "内在期待与担忧"},
            {"index": 9, "name": "结果", "meaning": "当前路径的走向"},
        ],
    },
]

SPREAD_BY_CODE = {s["code"]: s for s in SPREADS}
