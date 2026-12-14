"""西方占星本命盘引擎。

星历：Astronomy Engine v2.1.19（MIT，纯 Python），地心黄道视位置。
宫位系统：Porphyry / Equal / Whole Sign 三种，规则版本化。
 retrograde 由相邻时刻黄经差分判定；相位按标准容许度表计算。
"""

from __future__ import annotations

import math
from datetime import date, datetime, time, timedelta, timezone
from importlib.metadata import PackageNotFoundError, version
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import astronomy as ast

from backend.engines.base import MetaphysicsEngine

RULE_VERSION = "astro-2026.1"
SIGNS = ["白羊", "金牛", "双子", "巨蟹", "狮子", "处女", "天秤", "天蝎", "射手", "摩羯", "水瓶", "双鱼"]
BODIES = [
    ("Sun", ast.Body.Sun, "太阳"),
    ("Moon", ast.Body.Moon, "月亮"),
    ("Mercury", ast.Body.Mercury, "水星"),
    ("Venus", ast.Body.Venus, "金星"),
    ("Mars", ast.Body.Mars, "火星"),
    ("Jupiter", ast.Body.Jupiter, "木星"),
    ("Saturn", ast.Body.Saturn, "土星"),
    ("Uranus", ast.Body.Uranus, "天王星"),
    ("Neptune", ast.Body.Neptune, "海王星"),
    ("Pluto", ast.Body.Pluto, "冥王星"),
]
ASPECTS = [
    ("conjunction", "合相", 0.0, 8.0),
    ("opposition", "对相", 180.0, 8.0),
    ("square", "刑相", 90.0, 6.0),
    ("trine", "拱相", 120.0, 6.0),
    ("sextile", "六合", 60.0, 4.0),
    ("inconjunct", "梅花相", 150.0, 2.0),
    ("semi_square", "半刑", 45.0, 1.5),
    ("sesquiquadrate", "补八分相", 135.0, 1.5),
]


def engine_version() -> str:
    try:
        return f"astronomy-engine-{version('astronomy-engine')}"
    except PackageNotFoundError:
        return "astronomy-engine-unknown"


def normalize_angle(deg: float) -> float:
    return deg % 360.0


def sign_of(longitude: float) -> tuple[str, float]:
    longitude = normalize_angle(longitude)
    idx = int(longitude // 30) % 12
    return SIGNS[idx], round(longitude - idx * 30, 4)


def to_utc_time(input_data: dict[str, Any]) -> tuple[ast.Time, dict[str, Any]]:
    raw_date = input_data.get("birth_date")
    raw_time = input_data.get("birth_time")
    if isinstance(raw_date, str):
        raw_date = date.fromisoformat(raw_date[:10])
    if isinstance(raw_time, str):
        raw_time = time.fromisoformat(raw_time[:5])
    if raw_time is None:
        raw_time = time(12, 0)
    tz_name = input_data.get("birth_timezone") or "Asia/Shanghai"
    try:
        tz = ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError):
        tz = timezone.utc
    local_dt = datetime.combine(raw_date, raw_time, tzinfo=tz)
    utc_dt = local_dt.astimezone(timezone.utc)
    return (
        ast.Time.Make(utc_dt.year, utc_dt.month, utc_dt.day, utc_dt.hour, utc_dt.minute, utc_dt.second),
        {
            "birth_date": raw_date.isoformat(),
            "birth_time": raw_time.strftime("%H:%M"),
            "birth_timezone": tz_name,
            "utc_datetime": utc_dt.isoformat(),
            "longitude": float(input_data.get("longitude") or 120.0),
            "latitude": float(input_data.get("latitude") or 30.0),
            "time_accuracy": input_data.get("time_accuracy", "exact"),
        },
    )


def ecliptic_longitude(body: ast.Body, t: ast.Time) -> float:
    return normalize_angle(ast.Ecliptic(ast.GeoVector(body, t, True)).elon)


def angle_diff(a: float, b: float) -> float:
    d = abs(normalize_angle(a) - normalize_angle(b)) % 360
    return min(d, 360 - d)


def compute_angles(t: ast.Time, latitude: float, longitude: float) -> dict[str, float]:
    lst_hours = (ast.SiderealTime(t) + longitude / 15.0) % 24.0
    ramc = math.radians(lst_hours * 15.0)
    phi = math.radians(latitude)
    eps = math.radians(23.4392911)
    asc = math.degrees(math.atan2(-math.cos(ramc), math.sin(ramc) * math.cos(eps) + math.tan(phi) * math.sin(eps))) + 180.0
    mc = math.degrees(math.atan2(math.sin(ramc), math.cos(ramc) * math.cos(eps)))
    return {"ascendant": normalize_angle(asc), "midheaven": normalize_angle(mc), "ramc": normalize_angle(lst_hours * 15.0)}


def compute_houses(asc: float, mc: float, system: str) -> tuple[list[float], str]:
    """返回 12 宫宫头黄经。porphyry / equal / whole_sign。"""
    desc, ic = normalize_angle(asc + 180), normalize_angle(mc + 180)
    if system == "equal":
        return [normalize_angle(asc + 30 * i) for i in range(12)], "equal"
    if system == "whole_sign":
        sign_start = int(asc // 30) * 30
        return [normalize_angle(sign_start + 30 * i) for i in range(12)], "whole_sign"

    # Porphyry：把 ASC→IC→DES→MC→ASC 四个象限各三等分
    def arc(start: float, end: float, segments: int) -> list[float]:
        span = (end - start) % 360
        return [normalize_angle(start + span * i / segments) for i in range(segments)]

    cusps = [asc]
    cusps += arc(asc, ic, 3)[1:] + [ic]
    cusps += arc(ic, desc, 3)[1:] + [desc]
    cusps += arc(desc, mc, 3)[1:] + [mc]
    cusps += arc(mc, asc, 3)[1:]
    return cusps[:12], "porphyry"


def house_index(longitude: float, cusps: list[float]) -> int:
    """判定行星落在第几宫：从宫头顺时针（黄经递增）推进。"""
    for i in range(12):
        start, end = cusps[i], cusps[(i + 1) % 12]
        span = (end - start) % 360
        offset = (longitude - start) % 360
        if offset < span or span == 0:
            return i + 1
    return 1


SIGN_ELEMENTS = {
    "白羊": "火", "狮子": "火", "射手": "火",
    "金牛": "土", "处女": "土", "摩羯": "土",
    "双子": "风", "天秤": "风", "水瓶": "风",
    "巨蟹": "水", "天蝎": "水", "双鱼": "水",
}
SIGN_MODALITIES = {
    "白羊": "基本", "巨蟹": "基本", "天秤": "基本", "摩羯": "基本",
    "金牛": "固定", "狮子": "固定", "天蝎": "固定", "水瓶": "固定",
    "双子": "变动", "处女": "变动", "射手": "变动", "双鱼": "变动",
}


def compute_distributions(planets: list[dict[str, Any]]) -> dict[str, Any]:
    """元素与模式分布：按十颗行星落座统计，不含上升/中天。"""
    elements = {k: 0 for k in ("火", "土", "风", "水")}
    modalities = {k: 0 for k in ("基本", "固定", "变动")}
    for p in planets:
        elements[SIGN_ELEMENTS[p["sign"]]] += 1
        modalities[SIGN_MODALITIES[p["sign"]]] += 1
    total = len(planets) or 1
    dominant_element = max(elements, key=lambda k: elements[k])
    dominant_modality = max(modalities, key=lambda k: modalities[k])
    return {
        "elements": {k: {"count": v, "percentage": round(v / total * 100, 1)} for k, v in elements.items()},
        "modalities": {k: {"count": v, "percentage": round(v / total * 100, 1)} for k, v in modalities.items()},
        "dominant_element": dominant_element,
        "dominant_modality": dominant_modality,
        "basis": f"按 {len(planets)} 颗行星落座统计，不含上升与中天",
    }


class AstrologyEngine(MetaphysicsEngine):
    engine_type = "astrology"
    rule_version = RULE_VERSION
    engine_version = engine_version()

    def calculate(self, input_data: dict[str, Any], rule_version: str | None = None) -> dict[str, Any]:
        t, norm = to_utc_time(input_data)
        systems = ("porphyry", "equal", "whole_sign")
        house_system = input_data.get("house_system", "porphyry")
        if house_system not in systems:
            house_system = "porphyry"
        latitude, longitude = norm["latitude"], norm["longitude"]

        angles = compute_angles(t, latitude, longitude)
        cusps, used_system = compute_houses(angles["ascendant"], angles["midheaven"], house_system)

        planets = []
        for code, body, name_cn in BODIES:
            lon = ecliptic_longitude(body, t)
            lon_before = ecliptic_longitude(body, ast.Time(t.ut - 0.5))
            delta = (lon - lon_before + 180) % 360 - 180
            sign, degree = sign_of(lon)
            planets.append({
                "body": code,
                "name_cn": name_cn,
                "longitude": round(lon, 6),
                "sign": sign,
                "sign_degree": degree,
                "house": house_index(lon, cusps),
                "is_retrograde": delta < 0,
                "speed_deg_per_day": round(delta * 2, 6),
            })

        # 上升/中天作为虚拟点加入相位计算
        points = planets + [
            {"body": "Ascendant", "name_cn": "上升", "longitude": angles["ascendant"], "sign": sign_of(angles["ascendant"])[0]},
            {"body": "Midheaven", "name_cn": "中天", "longitude": angles["midheaven"], "sign": sign_of(angles["midheaven"])[0]},
        ]

        aspects = []
        for i, a in enumerate(points):
            for b in points[i + 1:]:
                diff = angle_diff(a["longitude"], b["longitude"])
                for code, name, angle, orb_limit in ASPECTS:
                    orb = abs(diff - angle)
                    if orb <= orb_limit:
                        aspects.append({
                            "body_a": a["body"],
                            "body_b": b["body"],
                            "body_a_name": a["name_cn"],
                            "body_b_name": b["name_cn"],
                            "aspect_type": code,
                            "aspect_name": name,
                            "angle": angle,
                            "orb": round(orb, 3),
                            "strength": round(1 - orb / orb_limit, 3),
                        })
                        break
        aspects.sort(key=lambda a: a["strength"], reverse=True)

        houses = []
        for i, cusp in enumerate(cusps):
            sign, degree = sign_of(cusp)
            houses.append({
                "house_number": i + 1,
                "cusp_longitude": round(cusp, 6),
                "sign": sign,
                "sign_degree": degree,
            })

        sun = next(p for p in planets if p["body"] == "Sun")
        moon = next(p for p in planets if p["body"] == "Moon")
        asc_sign = sign_of(angles["ascendant"])[0]

        return {
            "engine_type": self.engine_type,
            "rule_version": self.rule_version,
            "engine_version": self.engine_version,
            "input": norm,
            "house_system": used_system,
            "sun_sign": sun["sign"],
            "moon_sign": moon["sign"],
            "ascendant_sign": asc_sign,
            "midheaven_sign": sign_of(angles["midheaven"])[0],
            "ascendant_longitude": round(angles["ascendant"], 6),
            "midheaven_longitude": round(angles["midheaven"], 6),
            "planets": planets,
            "houses": houses,
            "aspects": aspects,
            "distributions": compute_distributions(planets),
            "limitations": ["未计算北交点等虚点（Astronomy Engine 不提供）", "宫位系统可配置，默认 Porphyry"],
            "license_note": "Astronomy Engine MIT License",
        }

    def validate(self, result: dict[str, Any]) -> list[str]:
        issues: list[str] = []
        if len(result.get("planets", [])) != len(BODIES):
            issues.append("行星数量不完整")
        if len(result.get("houses", [])) != 12:
            issues.append("宫位数量不为 12")
        for p in result.get("planets", []):
            if not 0 <= p["longitude"] < 360:
                issues.append(f"{p['body']} 黄经越界")
        if not result.get("sun_sign") or not result.get("ascendant_sign"):
            issues.append("太阳/上升星座缺失")
        if result.get("input", {}).get("time_accuracy") == "unknown":
            issues.append("出生时刻未知：上升与宫位使用占位时刻，不得作为真实结果解读")
        return issues

    def explain(self, result: dict[str, Any]) -> dict[str, Any]:
        return {
            "engine_type": self.engine_type,
            "rule_version": self.rule_version,
            "engine_version": self.engine_version,
            "facts": [
                {"label": "太阳", "value": f"{result['sun_sign']} {next(p['sign_degree'] for p in result['planets'] if p['body']=='Sun')}°"},
                {"label": "月亮", "value": result["moon_sign"]},
                {"label": "上升", "value": result["ascendant_sign"]},
                {"label": "中天", "value": result["midheaven_sign"]},
                {"label": "元素分布", "value": result["distributions"]["elements"]},
                {"label": "模式分布", "value": result["distributions"]["modalities"]},
                {"label": "主导元素", "value": result["distributions"]["dominant_element"]},
                {"label": "行星位置", "value": [f"{p['name_cn']} {p['sign']}{p['sign_degree']}° 第{p['house']}宫{'逆行' if p['is_retrograde'] else ''}" for p in result["planets"]]},
                {"label": "主要相位", "value": [f"{a['body_a_name']}-{a['body_b_name']} {a['aspect_name']}（容差{a['orb']}°）" for a in result["aspects"] if a["strength"] > 0.6][:12]},
            ],
            "limitations": result["limitations"],
        }


astrology_engine = AstrologyEngine()
