"""紫微斗数排盘引擎（iztro 规则内核）。

规则复杂且门派差异大，本项目不自研排盘算法，通过 Node sidecar 调用
iztro（MIT，v2.5.8），支持中州派/三合派/节气派与子初/子正换日配置。
"""

from __future__ import annotations

import json
import subprocess
from datetime import date, datetime, time
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

import httpx

from backend.core.config import settings
from backend.engines.base import EngineUnavailableError, MetaphysicsEngine

RULE_VERSION = "ziwei-iztro-2.5.8"
SIDECAR_DIR = Path(__file__).resolve().parent


def engine_version() -> str:
    return f"iztro-v2.5.8"


def time_to_index(t: time) -> int:
    """出生时辰序号：0=子(23-1)，1=丑 ... 12=晚子(23-24，子正换日)。"""
    if t.hour == 23:
        return 12
    return ((t.hour + 1) // 2) % 12


def normalize_ziwei_input(input_data: dict[str, Any]) -> dict[str, Any]:
    raw_date = input_data.get("birth_date")
    raw_time = input_data.get("birth_time")
    if isinstance(raw_date, str):
        raw_date = date.fromisoformat(raw_date[:10])
    if isinstance(raw_time, str):
        raw_time = time.fromisoformat(raw_time[:5])
    if raw_time is None:
        raw_time = time(12, 0)

    gender = input_data.get("gender", "male")
    return {
        "solarDate": raw_date.isoformat(),
        "timeIndex": 12 if input_data.get("zi_day_rule") == "zi_zheng" and raw_time.hour == 23
        else time_to_index(raw_time),
        "gender": "女" if gender == "female" else "男",
        "isFixLeap": bool(input_data.get("is_fix_leap", True)),
        "school": input_data.get("school", "zhongzhou"),
        "ziDayRule": input_data.get("zi_day_rule", "zi_chu"),
        "horoscopeDate": input_data.get("horoscope_date"),
        "time_accuracy": input_data.get("time_accuracy", "exact"),
        "birth_date": raw_date.isoformat(),
        "birth_time": raw_time.strftime("%H:%M"),
    }


def san_fang_si_zheng(palaces: list[dict[str, Any]]) -> dict[str, Any]:
    """命宫三方四正：本宫 + 地支三合两宫 + 地支六冲对宫。"""
    by_index = {p["index"]: p for p in palaces if "index" in p}
    ming = next((p for p in palaces if p.get("name") == "命宫"), None)
    if not ming:
        return {}
    base = ming["index"]
    picks = [(base, "本宫"), ((base + 4) % 12, "三合"), ((base + 8) % 12, "三合"), ((base + 6) % 12, "对宫")]
    return {
        "base": "命宫",
        "palaces": [
            {
                "relation": relation,
                "name": by_index[idx]["name"],
                "heavenly_stem": by_index[idx]["heavenlyStem"],
                "earthly_branch": by_index[idx]["earthlyBranch"],
                "major_stars": [s["name"] for s in by_index[idx].get("majorStars", [])],
                "minor_stars": [s["name"] for s in by_index[idx].get("minorStars", [])],
            }
            for idx, relation in picks if idx in by_index
        ],
        "rule": "本宫 + 地支三合两宫 + 地支六冲对宫",
    }


class ZiweiEngine(MetaphysicsEngine):
    engine_type = "ziwei"
    rule_version = RULE_VERSION
    engine_version = engine_version()

    def _call_sidecar(self, payload: dict[str, Any]) -> dict[str, Any]:
        """优先走常驻 sidecar，未启动时降级为一次性 Node 进程。"""
        try:
            with httpx.Client(timeout=settings.ziwei_sidecar_timeout) as client:
                resp = client.post(f"{settings.ziwei_sidecar_url}/calculate", json=payload)
                resp.raise_for_status()
                return resp.json()
        except (httpx.HTTPError, OSError):
            pass
        try:
            proc = subprocess.run(
                ["node", str(SIDECAR_DIR / "sidecar.js"), "--oneshot"],
                input=json.dumps(payload),
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
                cwd=str(SIDECAR_DIR),
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise EngineUnavailableError("紫微排盘服务暂不可用，请稍后重试") from exc
        if proc.returncode != 0:
            raise EngineUnavailableError("紫微排盘服务暂不可用，请稍后重试") from None
        return json.loads(proc.stdout)

    def calculate(self, input_data: dict[str, Any], rule_version: str | None = None) -> dict[str, Any]:
        norm = normalize_ziwei_input(input_data)
        raw = self._call_sidecar(norm)
        return {
            "engine_type": self.engine_type,
            "rule_version": self.rule_version,
            "engine_version": raw.get("engineVersion", self.engine_version),
            "input": norm,
            "solar_date": raw.get("solarDate"),
            "lunar_date": raw.get("lunarDate"),
            "chinese_date": raw.get("chineseDate"),
            "time": raw.get("time"),
            "time_range": raw.get("timeRange"),
            "sign": raw.get("sign"),
            "zodiac": raw.get("zodiac"),
            "soul": raw.get("soul"),
            "body": raw.get("body"),
            "ming_gong": raw.get("earthlyBranchOfSoulPalace"),
            "shen_gong": raw.get("earthlyBranchOfBodyPalace"),
            "ju_shu": raw.get("fiveElementsClass"),
            "school": raw.get("school"),
            "school_config": raw.get("schoolConfig"),
            "zi_day_rule": raw.get("ziDayRule"),
            "palaces": raw.get("palaces", []),
            "san_fang_si_zheng": san_fang_si_zheng(raw.get("palaces", [])),
            "si_hua": raw.get("siHua", {}),
            "da_xian": [
                {"name": p["name"], "branch": p["earthlyBranch"], "range": p["decadal"]["range"]}
                for p in raw.get("palaces", []) if p.get("decadal")
            ],
            "horoscope": raw.get("horoscope"),
            "license_note": "iztro MIT License；排盘结果由规则内核计算，AI 不得修改",
        }

    def validate(self, result: dict[str, Any]) -> list[str]:
        issues: list[str] = []
        palaces = result.get("palaces", [])
        if len(palaces) != 12:
            issues.append("十二宫数量不为 12")
        names = [p.get("name") for p in palaces]
        for required in ("命宫", "夫妻", "官禄", "财帛"):
            if required not in names:
                issues.append(f"缺少宫位：{required}")
        if not any(p.get("isBodyPalace") for p in palaces):
            issues.append("身宫标记缺失")
        if not result.get("ming_gong"):
            issues.append("命宫地支缺失")
        if not result.get("ju_shu"):
            issues.append("五行局缺失")
        if result.get("input", {}).get("time_accuracy") == "unknown":
            issues.append("出生时刻未知：时辰使用占位值，不得作为真实时辰解读")
        return issues

    def explain(self, result: dict[str, Any]) -> dict[str, Any]:
        facts = [
            {"label": "五行局", "value": result.get("ju_shu")},
            {"label": "命宫", "value": result.get("ming_gong")},
            {"label": "身宫", "value": result.get("shen_gong")},
            {"label": "命主", "value": result.get("soul")},
            {"label": "身主", "value": result.get("body")},
            {"label": "流派", "value": result.get("school")},
            {"label": "四化", "value": result.get("si_hua")},
            {"label": "命宫三方四正", "value": [
                f"{p['relation']}·{p['name']}（{p['heavenly_stem']}{p['earthly_branch']}）"
                f"{'：' + '、'.join(p['major_stars']) if p['major_stars'] else '：无主星'}"
                for p in result.get("san_fang_si_zheng", {}).get("palaces", [])
            ]},
        ]
        for p in result.get("palaces", []):
            stars = [s["name"] for s in p.get("majorStars", [])]
            if stars:
                facts.append({"label": f"{p['name']}主星", "value": stars})
        return {
            "engine_type": self.engine_type,
            "rule_version": self.rule_version,
            "engine_version": result.get("engine_version"),
            "facts": facts,
            "limitations": ["星曜位置由 iztro 规则内核计算，AI 不得增删或改写"],
        }


ziwei_engine = ZiweiEngine()
