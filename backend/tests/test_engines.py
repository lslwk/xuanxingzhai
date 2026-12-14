"""命理引擎测试：正确性、可复现性、规则差异、校验。"""

from __future__ import annotations

import json
from pathlib import Path

from backend.engines.astrology import astrology_engine
from backend.engines.bazi import BaziEngine, bazi_engine
from backend.engines.tarot import TAROT_CARDS, tarot_engine
from backend.engines.ziwei import ziwei_engine

CASES = json.loads(
    (Path(__file__).resolve().parents[1] / "database" / "test-data" / "engine_cases.json").read_text(encoding="utf-8")
)["cases"]


def test_bazi_known_pillars() -> None:
    case = next(c for c in CASES if "1990-05-20" in c["name"])
    result = bazi_engine.calculate(case["input"])
    pillars = [result["pillars"][k]["gan_zhi"] for k in ("year", "month", "day", "hour")]
    assert pillars == case["expected"]["bazi_pillars"]
    assert bazi_engine.validate(result) == []


def test_bazi_deterministic() -> None:
    case = CASES[0]
    a = bazi_engine.calculate(case["input"])
    b = bazi_engine.calculate(case["input"])
    assert a["pillars"] == b["pillars"]
    assert a["five_elements"] == b["five_elements"]
    assert a["rule_version"] == b["rule_version"]


def test_bazi_zi_day_rule_differs() -> None:
    case = next(c for c in CASES if "子时跨日" in c["name"])
    a = bazi_engine.calculate(case["input"])
    b = bazi_engine.calculate({**case["input"], "zi_day_rule": "zi_zheng"})
    assert a["pillars"]["day"]["gan_zhi"] != b["pillars"]["day"]["gan_zhi"]


def test_bazi_true_solar_time_correction() -> None:
    case = next(c for c in CASES if "真太阳时" in c["name"])
    result = bazi_engine.calculate(case["input"])
    correction = result["input"]["correction"]
    assert correction is not None
    assert correction["longitude_diff_minutes"] < -100


def test_bazi_unknown_time_flagged() -> None:
    case = next(c for c in CASES if "缺失出生时刻" in c["name"])
    result = bazi_engine.calculate(case["input"])
    issues = bazi_engine.validate(result)
    assert any("时柱" in i for i in issues)


def test_bazi_engine_version_is_recorded() -> None:
    result = bazi_engine.calculate(CASES[0]["input"])
    assert result["rule_version"].startswith("bazi-")
    assert "lunar-python" in result["engine_version"]
    assert BaziEngine().descriptor()["engine_type"] == "bazi"


def test_bazi_ten_god_matches_lunar_python_reference() -> None:
    """十神判定必须与 lunar-python 一致。

    财/官/印三组是「同阴阳为偏财/七杀/偏印」，与比劫、食伤的顺序相反。
    """
    from datetime import date, timedelta

    from lunar_python import Solar

    from backend.engines.bazi.engine import ten_god_of

    day = date(1990, 1, 1)
    while day < date(2030, 1, 1):
        for hour in (1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23):
            ec = Solar.fromYmdHms(day.year, day.month, day.day, hour, 0, 0).getLunar().getEightChar()
            day_stem = ec.getDayGan()
            for stem, expected in (
                (ec.getYearGan(), ec.getYearShiShenGan()),
                (ec.getMonthGan(), ec.getMonthShiShenGan()),
                (ec.getTimeGan(), ec.getTimeShiShenGan()),
            ):
                assert ten_god_of(day_stem, stem) == expected, (day, hour, day_stem, stem)
        day += timedelta(days=11)


def test_bazi_conclusion_layer_is_consistent() -> None:
    result = bazi_engine.calculate(CASES[0]["input"])
    strength, pattern, yong = result["strength"], result["pattern"], result["yong_shen"]

    assert strength["label"] in ("身强", "身弱", "中和")
    assert strength["extreme_candidate"] in (None, "从强", "从弱")
    assert pattern["name"].endswith("格")
    assert pattern["school"] == "子平月令透干法"
    assert pattern["source_stem"] in result["pillars"]["month"]["hidden_stems"]

    roles = {f["role"] for f in yong["favorable"]}
    assert roles == {"印星", "比劫"} if strength["label"] == "身弱" else roles == {"官杀", "食伤", "财星"}
    assert not roles & {f["role"] for f in yong["unfavorable"]}
    assert yong["cong_ge"] is not None if strength["extreme_candidate"] else yong["cong_ge"] is None


def test_bazi_san_yuan_and_xiao_yun() -> None:
    result = bazi_engine.calculate(CASES[0]["input"])
    for key in ("ming_gong", "tai_yuan", "shen_gong"):
        assert len(result["san_yuan"][key]["gan_zhi"]) == 2
        assert result["san_yuan"][key]["na_yin"]
    xiao_yun = result["luck_cycles"]["xiao_yun"]
    assert xiao_yun and all(len(x["gan_zhi"]) == 2 for x in xiao_yun)


def test_bazi_shen_sha_has_nature() -> None:
    result = bazi_engine.calculate(CASES[0]["input"])
    for item in result["shen_sha"]:
        assert item["nature"] in ("吉", "凶", "中性")


def test_ziwei_san_fang_si_zheng() -> None:
    result = ziwei_engine.calculate(
        {"birth_date": "1990-05-20", "birth_time": "12:00", "gender": "female", "school": "zhongzhou"}
    )
    san = result["san_fang_si_zheng"]
    names = {p["name"] for p in san["palaces"]}
    assert {"命宫", "财帛", "官禄", "迁移"} == names
    assert [p["relation"] for p in san["palaces"]].count("三合") == 2
    assert result["soul"] and result["body"]


def test_ziwei_twelve_palaces_and_determinism() -> None:
    payload = {"birth_date": "1990-05-20", "birth_time": "12:00", "gender": "female", "school": "zhongzhou"}
    a = ziwei_engine.calculate(payload)
    b = ziwei_engine.calculate(payload)
    assert len(a["palaces"]) == 12
    assert ziwei_engine.validate(a) == []
    assert [p["majorStars"] for p in a["palaces"]] == [p["majorStars"] for p in b["palaces"]]


def test_ziwei_school_config_differs() -> None:
    payload = {"birth_date": "1990-05-20", "birth_time": "12:00", "gender": "male"}
    a = ziwei_engine.calculate({**payload, "school": "zhongzhou"})
    b = ziwei_engine.calculate({**payload, "school": "sanhe"})
    assert a["school"] != b["school"]
    assert a["school_config"]["algorithm"] != b["school_config"]["algorithm"]


def test_tarot_no_duplicate_and_seeded_reproducible() -> None:
    a = tarot_engine.calculate({"spread_code": "celtic_cross", "question": "测试", "rng_seed": 7})
    b = tarot_engine.calculate({"spread_code": "celtic_cross", "question": "测试", "rng_seed": 7})
    assert len(a["draws"]) == 10
    assert len({d["card_index"] for d in a["draws"]}) == 10
    assert [d["card_index"] for d in a["draws"]] == [d["card_index"] for d in b["draws"]]
    assert tarot_engine.validate(a) == []


def test_tarot_deck_size() -> None:
    assert len(TAROT_CARDS) == 78
    assert len({c["card_index"] for c in TAROT_CARDS}) == 78


def test_astrology_sun_sign_and_houses() -> None:
    case = CASES[0]
    result = astrology_engine.calculate(case["input"])
    assert result["sun_sign"] == case["expected"]["sun_sign"]
    assert len(result["planets"]) == 10
    assert len(result["houses"]) == 12
    assert astrology_engine.validate(result) == []


def test_astrology_angles_opposite() -> None:
    result = astrology_engine.calculate(CASES[0]["input"])
    cusps = [h["cusp_longitude"] for h in result["houses"]]
    def angular_diff(a: float, b: float) -> float:
        d = abs(a - b) % 360
        return min(d, 360 - d)

    assert abs(angular_diff(cusps[6], cusps[0]) - 180) < 0.001
    assert abs(angular_diff(cusps[3], cusps[9]) - 180) < 0.001


def test_astrology_house_system_configurable() -> None:
    payload = CASES[0]["input"]
    a = astrology_engine.calculate({**payload, "house_system": "equal"})
    b = astrology_engine.calculate({**payload, "house_system": "whole_sign"})
    assert a["house_system"] == "equal"
    assert b["house_system"] == "whole_sign"
    assert a["houses"][1]["cusp_longitude"] != b["houses"][1]["cusp_longitude"]


def test_astrology_distributions_and_aspect_order() -> None:
    result = astrology_engine.calculate(CASES[0]["input"])
    dist = result["distributions"]
    assert sum(v["count"] for v in dist["elements"].values()) == len(result["planets"])
    assert sum(v["count"] for v in dist["modalities"].values()) == len(result["planets"])
    assert dist["dominant_element"] in ("火", "土", "风", "水")
    strengths = [a["strength"] for a in result["aspects"]]
    assert strengths == sorted(strengths, reverse=True)
    assert all(a["aspect_name"] != "不合相" for a in result["aspects"])
