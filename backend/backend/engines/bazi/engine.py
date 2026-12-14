"""八字排盘引擎。

计算内核：
- 历法、节气、四柱、十神、藏干、纳音、十二长生、大运：lunar-python（6tail，MIT）
- 真太阳时修正、五行强弱评分、神煞标记、流月：本项目自研，规则版本化

原则：计算与解释分离。本模块只输出结构化事实与规则标记，不生成运程判断。
"""

from __future__ import annotations

import math
from datetime import date, datetime, time, timedelta, timezone
from importlib.metadata import PackageNotFoundError, version
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from lunar_python import Lunar, Solar

from backend.engines.base import MetaphysicsEngine

RULE_VERSION = "bazi-2026.1"

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
ELEMENTS = {"甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土", "己": "土",
            "庚": "金", "辛": "金", "壬": "水", "癸": "水"}
YIN_YANG = {s: ("阳" if i % 2 == 0 else "阴") for i, s in enumerate(STEMS)}

HIDDEN_STEMS = {
    "子": ["癸"], "丑": ["己", "癸", "辛"], "寅": ["甲", "丙", "戊"],
    "卯": ["乙"], "辰": ["戊", "乙", "癸"], "巳": ["丙", "戊", "庚"],
    "午": ["丁", "己"], "未": ["己", "丁", "乙"], "申": ["庚", "壬", "戊"],
    "酉": ["辛"], "戌": ["戊", "辛", "丁"], "亥": ["壬", "甲"],
}
HIDDEN_WEIGHTS = [1.2, 0.6, 0.3]

GENERATES = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}  # 我生
OVERCOMES = {"木": "土", "火": "金", "土": "水", "金": "木", "水": "火"}  # 我克
GENERATED_BY = {v: k for k, v in GENERATES.items()}  # 生我
OVERCOME_BY = {v: k for k, v in OVERCOMES.items()}  # 克我

PATTERN_NAMES = {
    "正官": "正官格", "七杀": "七杀格", "正印": "正印格", "偏印": "偏印格",
    "食神": "食神格", "伤官": "伤官格", "正财": "正财格", "偏财": "偏财格",
    "比肩": "建禄格", "劫财": "月刃格",
}

SHEN_SHA_NATURE = {
    "天乙贵人": "吉", "文昌贵人": "吉", "禄神": "吉", "羊刃": "凶",
    "驿马": "中性", "桃花": "中性", "华盖": "中性",
}

SEASON_ELEMENT = {2: "木", 3: "木", 4: "火", 5: "火", 6: "土", 7: "金",
                  8: "金", 9: "水", 10: "水", 11: "土", 12: "土", 1: "土"}

SHEN_SHA_TABLES: dict[str, dict[str, str]] = {
    # 天乙贵人：以日干查四柱地支（传统口诀，三合/通用）
    "天乙贵人": {"甲": "丑未", "戊": "丑未", "庚": "丑未", "乙": "子申", "己": "子申",
             "丙": "亥酉", "丁": "亥酉", "壬": "卯巳", "癸": "卯巳", "辛": "寅午"},
    # 文昌贵人：以日干查地支
    "文昌贵人": {"甲": "巳", "乙": "午", "丙": "申", "戊": "申", "丁": "酉", "己": "酉",
             "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯"},
    # 禄神：以日干查地支
    "禄神": {"甲": "寅", "乙": "卯", "丙": "巳", "丁": "午", "戊": "巳",
           "己": "午", "庚": "申", "辛": "酉", "壬": "亥", "癸": "子"},
    # 羊刃：以日干查地支
    "羊刃": {"甲": "卯", "乙": "寅", "丙": "午", "丁": "巳", "戊": "午",
           "己": "巳", "庚": "酉", "辛": "申", "壬": "子", "癸": "亥"},
}
TRINE_GROUPS = [
    (["申", "子", "辰"], {"驿马": "寅", "桃花": "酉", "华盖": "辰"}),
    (["寅", "午", "戌"], {"驿马": "申", "桃花": "卯", "华盖": "戌"}),
    (["巳", "酉", "丑"], {"驿马": "亥", "桃花": "午", "华盖": "丑"}),
    (["亥", "卯", "未"], {"驿马": "巳", "桃花": "子", "华盖": "未"}),
]


def engine_version() -> str:
    try:
        return f"lunar-python-{version('lunar-python')}"
    except PackageNotFoundError:
        return "lunar-python-unknown"


def equation_of_time_minutes(day_of_year: int) -> float:
    """均时差近似（Spencer / NOAA 简化式），精度约 ±0.5 分钟。"""
    b = 2.0 * math.pi * (day_of_year - 81) / 364.0
    return 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)


def standard_meridian(timezone_name: str, local_date: date) -> float:
    """取该日期的有效 UTC 偏移对应的标准子午线经度。"""
    try:
        tz = ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError):
        tz = timezone.utc
    offset = local_date and datetime.combine(local_date, time(12, 0), tzinfo=tz).utcoffset()
    return (offset.total_seconds() / 3600.0) if offset else 0.0


def apply_true_solar_time(
    local_date: date,
    local_time: time,
    timezone_name: str,
    longitude: float,
) -> tuple[date, time, dict[str, Any]]:
    """真太阳时修正：时钟时间 + 经度时差 + 均时差。"""
    doy = local_date.timetuple().tm_yday
    eot = equation_of_time_minutes(doy)
    meridian = standard_meridian(timezone_name, local_date)
    lon_diff = (longitude - meridian * 15.0) * 4.0
    delta = timedelta(minutes=eot + lon_diff)
    corrected = datetime.combine(local_date, local_time) + delta
    return corrected.date(), corrected.time(), {
        "equation_of_time_minutes": round(eot, 4),
        "longitude_diff_minutes": round(lon_diff, 4),
        "standard_meridian_hours": round(meridian, 4),
        "total_correction_minutes": round(eot + lon_diff, 4),
    }


def normalize_birth_input(input_data: dict[str, Any]) -> dict[str, Any]:
    """把档案出生资料标准化为引擎输入。

    支持 date/time 对象或 ISO 字符串。未知时辰用 time(12, 0) 占位，
    但 time_accuracy 明确标记为 unknown，并禁止伪造时辰标记。
    """
    raw_date = input_data.get("birth_date")
    raw_time = input_data.get("birth_time")
    if isinstance(raw_date, str):
        raw_date = date.fromisoformat(raw_date[:10])
    if not isinstance(raw_date, date):
        raise ValueError("birth_date 必须是日期或 YYYY-MM-DD 字符串")

    time_accuracy = input_data.get("time_accuracy", "exact")
    if isinstance(raw_time, str):
        raw_time = time.fromisoformat(raw_time[:5]) if len(raw_time) >= 5 else time(12, 0)
    if raw_time is None:
        raw_time = time(12, 0) if time_accuracy == "unknown" else time(12, 0)

    timezone_name = input_data.get("birth_timezone") or "Asia/Shanghai"
    longitude = float(input_data.get("longitude") if input_data.get("longitude") is not None else 120.0)
    latitude = float(input_data.get("latitude") if input_data.get("latitude") is not None else 30.0)
    calendar_type = input_data.get("calendar_type", "gregorian")
    lunar_date = input_data.get("lunar_date")  # 可选：{year, month, day, is_leap}

    correction: dict[str, Any] | None = None
    calc_date, calc_time = raw_date, raw_time
    if input_data.get("true_solar_time") and longitude is not None:
        calc_date, calc_time, correction = apply_true_solar_time(
            raw_date, raw_time, timezone_name, longitude
        )

    if calendar_type == "lunar" and lunar_date:
        lunar = Lunar.fromYmdHms(
            int(lunar_date["year"]), int(lunar_date["month"]),
            int(lunar_date["day"]), calc_time.hour, calc_time.minute, 0,
        )
        solar = lunar.getSolar()
        calc_date, calc_time = date(solar.getYear(), solar.getMonth(), solar.getDay()), calc_time
    else:
        solar = Solar.fromYmdHms(
            calc_date.year, calc_date.month, calc_date.day,
            calc_time.hour, calc_time.minute, 0,
        )

    return {
        "raw_date": raw_date.isoformat(),
        "raw_time": raw_time.strftime("%H:%M"),
        "calc_date": calc_date.isoformat(),
        "calc_time": calc_time.strftime("%H:%M"),
        "calendar_type": calendar_type,
        "birth_timezone": timezone_name,
        "longitude": longitude,
        "latitude": latitude,
        "time_accuracy": time_accuracy,
        "true_solar_time": bool(input_data.get("true_solar_time")),
        "zi_day_rule": input_data.get("zi_day_rule", "zi_chu"),
        "gender": input_data.get("gender", "male"),
        "correction": correction,
        "_solar": solar,
    }


def compute_five_elements(pillars: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """五行强弱评分（本项目规则，版本 bazi-2026.1）。

    权重：天干 1.0；地支本气 1.2 / 中气 0.6 / 余气 0.3；月令当旺五行为 +2.0。
    分数仅用于结构化描述，不等同于传统旺衰判断结论。
    """
    scores = {e: 0.0 for e in ["木", "火", "土", "金", "水"]}
    month_branch = pillars["month"]["branch"]
    month_element = ELEMENTS[HIDDEN_STEMS[month_branch][0]]
    season_boost = SEASON_ELEMENT.get(int(pillars["_month_number"]), month_element)

    for name, pillar in pillars.items():
        if name.startswith("_"):
            continue
        stem = pillar["stem"]
        scores[ELEMENTS[stem]] += 1.0
        for idx, hidden in enumerate(pillar.get("hidden_stems", [])):
            scores[ELEMENTS[hidden]] += HIDDEN_WEIGHTS[min(idx, 2)]
        if pillar["branch"] == month_branch:
            scores[ELEMENTS[HIDDEN_STEMS[month_branch][0]]] += 2.0

    scores[season_boost] += 0.8
    total = sum(scores.values()) or 1.0
    percentages = {k: round(v / total * 100, 2) for k, v in scores.items()}
    day_element = ELEMENTS[pillars["day"]["stem"]]
    producer_stem = next(s for s, e in ELEMENTS.items() if e == GENERATED_BY[day_element])
    self_side = percentages[day_element] + percentages[ELEMENTS[producer_stem]]
    return {
        "scores": {k: round(v, 3) for k, v in scores.items()},
        "percentages": percentages,
        "day_element": day_element,
        "self_side_percentage": round(self_side, 2),
        "strong_tendency": self_side > 50.0,
        "rule": "天干1.0/地支本气1.2/中气0.6/余气0.3/月令+2.0/季节旺+0.8；同党=日主五行+生我五行",
        "rule_version": RULE_VERSION,
    }


def compute_shen_sha(pillars: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    """神煞标记（传统口诀，标记流派与规则来源）。"""
    branches = [p["branch"] for p in pillars.values() if isinstance(p, dict) and "branch" in p]
    day_stem = pillars["day"]["stem"]
    year_branch = pillars["year"]["branch"]
    found: list[dict[str, str]] = []

    for name, table in SHEN_SHA_TABLES.items():
        targets = table.get(day_stem, "")
        hits = [b for b in branches if b in targets]
        if hits:
            found.append({
                "name": name,
                "nature": SHEN_SHA_NATURE.get(name, "中性"),
                "basis": f"日干{day_stem}",
                "branches": "、".join(dict.fromkeys(hits)),
                "school": "通用",
                "source": "传统口诀表（本项目数据表 bazi_rule_version=" + RULE_VERSION + "）",
            })

    for group, mapping in TRINE_GROUPS:
        if year_branch in group:
            for name, target in mapping.items():
                hits = [b for b in branches if b == target]
                if hits:
                    found.append({
                        "name": name,
                        "nature": SHEN_SHA_NATURE.get(name, "中性"),
                        "basis": f"年支{year_branch}三合局",
                        "branches": "、".join(hits),
                        "school": "三合派",
                        "source": "传统口诀表（本项目数据表 bazi_rule_version=" + RULE_VERSION + "）",
                    })
            break
    return found


def compute_pattern(pillars: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """格局：子平月令透干法。

    取月支藏干中透出天干者成格；都不透则取月支本气论格。
    """
    day_stem = pillars["day"]["stem"]
    month_branch = pillars["month"]["branch"]
    candidates = HIDDEN_STEMS[month_branch]
    # 透干只看年/月/时干；日干是日主本身，不参与
    transparent_stems = {pillars[k]["stem"] for k in ("year", "month", "hour")}

    chosen = candidates[0]
    basis = f"月支{month_branch}本气「{chosen}」未透干，取本气论格"
    for idx, stem in enumerate(candidates):
        if stem in transparent_stems:
            chosen = stem
            basis = f"月支{month_branch}{'本气' if idx == 0 else '藏干'}「{stem}」透于天干"
            break

    ten_god = ten_god_of(day_stem, chosen)
    return {
        "name": PATTERN_NAMES[ten_god],
        "ten_god": ten_god,
        "source_stem": chosen,
        "month_branch": month_branch,
        "transparent": chosen in transparent_stems,
        "basis": basis,
        "school": "子平月令透干法",
        "rule_version": RULE_VERSION,
    }


def compute_strength(five_elements: dict[str, Any]) -> dict[str, Any]:
    """身强弱：按同党占比分三档，并标记从格候选。"""
    pct = five_elements["self_side_percentage"]
    if pct >= 60:
        label = "身强"
    elif pct <= 40:
        label = "身弱"
    else:
        label = "中和"

    if pct <= 25:
        extreme = "从弱"
    elif pct >= 75:
        extreme = "从强"
    else:
        extreme = None

    return {
        "label": label,
        "self_side_percentage": pct,
        "extreme_candidate": extreme,
        "basis": "同党（日主五行 + 生我五行）占比",
        "rule": five_elements["rule"],
        "rule_version": RULE_VERSION,
    }


def compute_yong_shen(pillars: dict[str, dict[str, Any]], strength: dict[str, Any]) -> dict[str, Any]:
    """喜用神与忌神。

    主结果按扶抑法给出。从格候选只给替代取法并标注需人工复核，
    因为百分比阈值无法替代「日主是否通根」这一传统判据。
    """
    day_element = ELEMENTS[pillars["day"]["stem"]]
    roles = {
        "比劫": day_element,
        "印星": GENERATED_BY[day_element],
        "食伤": GENERATES[day_element],
        "财星": OVERCOMES[day_element],
        "官杀": OVERCOME_BY[day_element],
    }

    def pick(names: list[str]) -> list[dict[str, str]]:
        return [{"role": r, "element": roles[r]} for r in names]

    if strength["label"] == "身弱":
        favorable, note = ["印星", "比劫"], "身弱：扶抑取用，喜印比生扶，忌财官食伤克泄"
    else:
        favorable, note = ["官杀", "食伤", "财星"], "身强或中和：扶抑取用，喜财官食伤克泄，忌印比生扶"
    unfavorable = [r for r in roles if r not in favorable]

    cong_ge = None
    if strength["extreme_candidate"] == "从弱":
        cong_ge = {
            "candidate": "从弱",
            "favorable": pick(["财星", "官杀", "食伤"]),
            "unfavorable": pick(["印星", "比劫"]),
            "note": "若成立从弱格，取用与扶抑相反。需结合日主是否通根、是否得印星生扶判断，本结果不做定性。",
        }
    elif strength["extreme_candidate"] == "从强":
        cong_ge = {
            "candidate": "从强",
            "favorable": pick(["印星", "比劫"]),
            "unfavorable": pick(["财星", "官杀", "食伤"]),
            "note": "若成立从强格，取用与扶抑相反。需结合日主是否专旺成局判断，本结果不做定性。",
        }

    month_branch = pillars["month"]["branch"]
    tiao_hou = None
    if month_branch in ("亥", "子", "丑"):
        tiao_hou = {"need": "火", "reason": f"生于{month_branch}月，水冷金寒，喜火暖局"}
    elif month_branch in ("巳", "午", "未"):
        tiao_hou = {"need": "水", "reason": f"生于{month_branch}月，火炎土燥，喜水润局"}

    return {
        "method": "扶抑法",
        "note": note,
        "favorable": pick(favorable),
        "unfavorable": pick(unfavorable),
        "cong_ge": cong_ge,
        "tiao_hou": tiao_hou,
        "school": "扶抑法（子平）",
        "rule_version": RULE_VERSION,
    }


def compute_liu_yue(liu_year_gan: str) -> list[dict[str, Any]]:
    """流月干支：五虎遁元（寅月起丙/戊/庚/壬/甲）。"""
    stem_start = {"甲": 2, "己": 2, "乙": 4, "庚": 4, "丙": 6, "辛": 6,
                  "丁": 8, "壬": 8, "戊": 0, "癸": 0}[liu_year_gan]  # 索引：丙=2,戊=4...
    months = []
    for idx in range(12):
        branch = BRANCHES[(2 + idx) % 12]  # 寅月起
        stem = STEMS[(stem_start + idx) % 10]
        months.append({"sequence": idx + 1, "gan_zhi": stem + branch, "approx_month": idx + 1})
    return months


class BaziEngine(MetaphysicsEngine):
    engine_type = "bazi"
    rule_version = RULE_VERSION
    engine_version = engine_version()

    def calculate(self, input_data: dict[str, Any], rule_version: str | None = None) -> dict[str, Any]:
        norm = normalize_birth_input(input_data)
        solar: Solar = norm.pop("_solar")
        lunar: Lunar = solar.getLunar()
        eight_char = lunar.getEightChar()

        # 子初换日（默认）：23:00 起算当日；子正换日：23:00 起算次日
        zi_rule = norm.get("zi_day_rule", "zi_chu")
        eight_char.setSect(1 if zi_rule == "zi_chu" else 2)

        pillar_keys = [("year", "getYear"), ("month", "getMonth"),
                       ("day", "getDay"), ("hour", "getTime")]
        pillars: dict[str, Any] = {}
        for key, method in pillar_keys:
            ganzhi = getattr(eight_char, method)()
            stem, branch = ganzhi[0], ganzhi[1]
            hidden = getattr(eight_char, f"{method}HideGan")()
            ten_god_stem = getattr(eight_char, f"{method}ShiShenGan")()
            ten_god_branch = getattr(eight_char, f"{method}ShiShenZhi")()
            pillars[key] = {
                "stem": stem,
                "branch": branch,
                "gan_zhi": ganzhi,
                "hidden_stems": list(hidden),
                "ten_god_stem": ten_god_stem,
                "ten_gods_branch": list(ten_god_branch),
                "na_yin": getattr(eight_char, f"{method}NaYin")(),
                "twelve_stage": getattr(eight_char, f"{method}DiShi")(),
                "xun_kong": getattr(eight_char, f"{method}XunKong")(),
            }
        pillars["_month_number"] = solar.getMonth()

        five_elements = compute_five_elements(pillars)
        pillars.pop("_month_number", None)

        gender = norm.get("gender", "male")
        yun = eight_char.getYun(1 if gender == "male" else 0)
        da_yun = []
        xiao_yun = []
        for idx, dy in enumerate(yun.getDaYun()):
            if idx == 0:
                # 第 0 项为未起运阶段，只取小运
                xiao_yun = [
                    {"year": xy.getYear(), "age": xy.getAge(), "gan_zhi": xy.getGanZhi()}
                    for xy in dy.getXiaoYun()
                ]
                continue
            da_yun.append({
                "sequence": idx,
                "gan_zhi": dy.getGanZhi(),
                "start_year": dy.getStartYear(),
                "end_year": dy.getEndYear(),
                "start_age": dy.getStartAge(),
                "end_age": dy.getEndAge(),
                "ten_god": ten_god_of(pillars["day"]["stem"], dy.getGanZhi()[0]),
            })

        strength = compute_strength(five_elements)

        # 流年：以当前大运区间列出，最多 10 年
        liu_nian = []
        base_year = datetime.now().year
        for dy in yun.getDaYun():
            years = dy.getLiuNian()
            for ln in years:
                y = ln.getYear()
                if base_year <= y <= base_year + 9:
                    liu_nian.append({
                        "year": y,
                        "age": ln.getAge(),
                        "gan_zhi": ln.getGanZhi(),
                        "ten_god": ten_god_of(pillars["day"]["stem"], ln.getGanZhi()[0]),
                    })
            if len(liu_nian) >= 10:
                break
        liu_nian = liu_nian[:10]

        current_year_gan = liu_nian[0]["gan_zhi"][0] if liu_nian else da_yun[0]["gan_zhi"][0] if da_yun else "甲"

        result = {
            "engine_type": self.engine_type,
            "rule_version": self.rule_version,
            "engine_version": self.engine_version,
            "input": norm,
            "lunar": {
                "year_in_chinese": lunar.getYearInChinese(),
                "month_in_chinese": lunar.getMonthInChinese(),
                "day_in_chinese": lunar.getDayInChinese(),
                "year_gan_zhi": lunar.getYearInGanZhi(),
                "month_gan_zhi": lunar.getMonthInGanZhi(),
                "day_gan_zhi": lunar.getDayInGanZhi(),
                "time_gan_zhi": lunar.getTimeInGanZhi(),
                "zodiac": lunar.getYearShengXiao(),
                "jie_qi": lunar.getJieQi(),
            },
            "pillars": pillars,
            "five_elements": five_elements,
            "strength": strength,
            "pattern": compute_pattern(pillars),
            "yong_shen": compute_yong_shen(pillars, strength),
            "san_yuan": {
                "ming_gong": {"gan_zhi": eight_char.getMingGong(), "na_yin": eight_char.getMingGongNaYin()},
                "tai_yuan": {"gan_zhi": eight_char.getTaiYuan(), "na_yin": eight_char.getTaiYuanNaYin()},
                "shen_gong": {"gan_zhi": eight_char.getShenGong(), "na_yin": eight_char.getShenGongNaYin()},
            },
            "ten_gods": {
                "year": pillars["year"]["ten_god_stem"],
                "month": pillars["month"]["ten_god_stem"],
                "day": "日主",
                "hour": pillars["hour"]["ten_god_stem"],
                "hidden": {k: v["ten_gods_branch"] for k, v in pillars.items()},
            },
            "shen_sha": compute_shen_sha(pillars),
            "luck_cycles": {
                "start_year": yun.getStartYear(),
                "start_month": yun.getStartMonth(),
                "start_day": yun.getStartDay(),
                "start_solar": str(yun.getStartSolar()) if yun.getStartSolar() else None,
                "direction": "顺行" if yun.getGender() == 1 and YIN_YANG[pillars["year"]["stem"]] == "阳" else "逆行",
                "da_yun": da_yun,
                "liu_nian": liu_nian,
                "liu_yue": compute_liu_yue(current_year_gan),
                "xiao_yun": xiao_yun,
            },
        }
        return result

    def validate(self, result: dict[str, Any]) -> list[str]:
        issues: list[str] = []
        pillars = result.get("pillars", {})
        for key in ("year", "month", "day", "hour"):
            p = pillars.get(key, {})
            if len(p.get("gan_zhi", "")) != 2:
                issues.append(f"{key}柱缺失或格式错误")
            if not p.get("hidden_stems"):
                issues.append(f"{key}柱藏干缺失")
        if result.get("input", {}).get("time_accuracy") == "unknown":
            issues.append("出生时刻未知：时柱使用占位值，不得作为真实时辰解读")
        if not result.get("five_elements", {}).get("scores"):
            issues.append("五行评分缺失")
        return issues

    def explain(self, result: dict[str, Any]) -> dict[str, Any]:
        """AI 可引用的事实清单：只包含计算结果，不含结论。"""
        pillars = result["pillars"]
        return {
            "engine_type": self.engine_type,
            "rule_version": self.rule_version,
            "engine_version": self.engine_version,
            "facts": [
                {"label": "四柱", "value": " ".join(pillars[k]["gan_zhi"] for k in ("year", "month", "day", "hour"))},
                {"label": "日主", "value": pillars["day"]["stem"]},
                {"label": "五行分布", "value": result["five_elements"]["percentages"]},
                {"label": "身强弱", "value": result["strength"]["label"]},
                {"label": "格局", "value": f"{result['pattern']['name']}（{result['pattern']['basis']}）"},
                {"label": "喜用神", "value": [f"{x['role']}{x['element']}" for x in result["yong_shen"]["favorable"]]},
                {"label": "忌神", "value": [f"{x['role']}{x['element']}" for x in result["yong_shen"]["unfavorable"]]},
                {"label": "三垣", "value": {
                    "命宫": result["san_yuan"]["ming_gong"]["gan_zhi"],
                    "胎元": result["san_yuan"]["tai_yuan"]["gan_zhi"],
                    "身宫": result["san_yuan"]["shen_gong"]["gan_zhi"],
                }},
                {"label": "旬空", "value": {k: pillars[k]["xun_kong"] for k in ("year", "month", "day", "hour")}},
                {"label": "十神", "value": result["ten_gods"]},
                {"label": "纳音", "value": [pillars[k]["na_yin"] for k in ("year", "month", "day", "hour")]},
                {"label": "十二长生", "value": [pillars[k]["twelve_stage"] for k in ("year", "month", "day", "hour")]},
                {"label": "神煞标记", "value": result["shen_sha"]},
                {"label": "大运", "value": result["luck_cycles"]["da_yun"][:4]},
                {"label": "流年", "value": result["luck_cycles"]["liu_nian"][:3]},
            ],
            "limitations": [
                "出生时刻未知时不得解读时柱",
                "神煞仅作标记，不作确定性判断",
                "格局与喜用神按所标注流派规则判定，不同流派结论可能不同",
            ],
        }


def ten_god_of(day_stem: str, target_stem: str) -> str:
    """十神：以日干为我，按五行关系 + 阴阳同异判定。"""
    day_element = ELEMENTS[day_stem]
    target_element = ELEMENTS[target_stem]
    same_polarity = (STEMS.index(day_stem) - STEMS.index(target_stem)) % 2 == 0
    if day_element == target_element:
        names = ("比肩", "劫财")
    elif GENERATES[day_element] == target_element:
        names = ("食神", "伤官")
    elif OVERCOMES[day_element] == target_element:
        names = ("偏财", "正财")
    elif OVERCOME_BY[day_element] == target_element:
        names = ("七杀", "正官")
    else:
        names = ("偏印", "正印")
    return names[0] if same_polarity else names[1]


bazi_engine = BaziEngine()
