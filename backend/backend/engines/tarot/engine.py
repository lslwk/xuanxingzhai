"""塔罗抽牌引擎。

随机源必须为服务端 secrets.SystemRandom；抽牌记录由 API 层落库，
因此刷新页面后历史抽牌不会重新生成。测试可传 rng_seed 复现。
"""

from __future__ import annotations

import random
import secrets
from typing import Any

from backend.engines.base import MetaphysicsEngine
from backend.engines.tarot.cards import TAROT_CARDS
from backend.engines.tarot.spreads import SPREAD_BY_CODE, SPREADS

RULE_VERSION = "tarot-2026.1"
ENGINE_VERSION = "zw-tarot-py-1.0"


class TarotEngine(MetaphysicsEngine):
    engine_type = "tarot"
    rule_version = RULE_VERSION
    engine_version = ENGINE_VERSION

    def calculate(self, input_data: dict[str, Any], rule_version: str | None = None) -> dict[str, Any]:
        spread_code = input_data.get("spread_code", "three")
        spread = SPREAD_BY_CODE.get(spread_code)
        if spread is None:
            raise ValueError(f"未知牌阵：{spread_code}")

        seeded = input_data.get("rng_seed")
        rng: random.Random | Any = random.Random(seeded) if seeded is not None else secrets.SystemRandom()

        # Fisher-Yates：使用服务端随机数，不放回抽样
        deck = list(range(len(TAROT_CARDS)))
        rng.shuffle(deck)
        count = spread["card_count"] if "card_count" in spread else len(spread["positions"])
        chosen = deck[:count]

        draws = []
        for pos, card_index in zip(spread["positions"], chosen):
            card = TAROT_CARDS[card_index]
            is_reversed = bool(rng.getrandbits(1))
            draws.append({
                "position_index": pos["index"],
                "position_name": pos["name"],
                "position_meaning": pos["meaning"],
                "card_index": card["card_index"],
                "card_name": card["name_cn"],
                "card_name_en": card["name_en"],
                "arcana": card["arcana"],
                "suit": card["suit"],
                "is_reversed": is_reversed,
                "orientation": "逆位" if is_reversed else "正位",
                "keywords": card["reversed_keywords"] if is_reversed else card["upright_keywords"],
                "meaning": card["reversed_meaning"] if is_reversed else card["upright_meaning"],
            })

        return {
            "engine_type": self.engine_type,
            "rule_version": self.rule_version,
            "engine_version": self.engine_version,
            "input": {
                "spread_code": spread_code,
                "question": input_data.get("question", ""),
                "topic": input_data.get("topic", spread["topic"]),
                "rng_algorithm": "secrets.SystemRandom" if seeded is None else "random.Random(seeded)",
                "rng_seed": seeded,
            },
            "spread": {
                "code": spread["code"],
                "name_cn": spread["name_cn"],
                "positions": spread["positions"],
            },
            "draws": draws,
            "deck_size": len(TAROT_CARDS),
            "license_note": "牌义为本项目原创中文内容；韦特牌体系名称属公共领域",
        }

    def validate(self, result: dict[str, Any]) -> list[str]:
        issues: list[str] = []
        draws = result.get("draws", [])
        positions = result.get("spread", {}).get("positions", [])
        if len(draws) != len(positions):
            issues.append("抽牌数量与牌阵位置数量不一致")
        indices = [d["card_index"] for d in draws]
        if len(set(indices)) != len(indices):
            issues.append("同一牌阵中出现重复牌面")
        if any(not 0 <= i < len(TAROT_CARDS) for i in indices):
            issues.append("牌面索引越界")
        return issues

    def explain(self, result: dict[str, Any]) -> dict[str, Any]:
        return {
            "engine_type": self.engine_type,
            "rule_version": self.rule_version,
            "engine_version": self.engine_version,
            "facts": [
                {
                    "label": f"{d['position_name']}（{d['orientation']}）",
                    "value": f"{d['card_name']}：{'、'.join(d['keywords'])}。{d['meaning']}",
                }
                for d in result["draws"]
            ],
            "limitations": ["塔罗用于娱乐与自我反思，不作医疗、法律、投资等决策依据"],
        }


tarot_engine = TarotEngine()
