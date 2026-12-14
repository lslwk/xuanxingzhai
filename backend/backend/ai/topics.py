"""命盘关键议题识别。

全部议题由已落库命盘事实按固定规则推导，标题与依据都是可核对的事实陈述，
不含吉凶断语，也不调用大模型。付费解锁的是针对每条议题的个性化解读，不是议题本身。
"""

from __future__ import annotations

from typing import Any

BRANCH_CLASH = [("子", "午"), ("丑", "未"), ("寅", "申"), ("卯", "酉"), ("辰", "戌"), ("巳", "亥")]
BRANCH_HARMONY = [("子", "丑"), ("寅", "亥"), ("卯", "戌"), ("辰", "酉"), ("巳", "申"), ("午", "未")]
PILLAR_LABELS = {"year": "年柱", "month": "月柱", "day": "日柱", "hour": "时柱"}


def _topic(key: str, category: str, title: str, basis: str) -> dict[str, str]:
    return {"key": key, "category": category, "title": title, "basis": basis}


def bazi_topics(result: dict[str, Any]) -> list[dict[str, str]]:
    topics: list[dict[str, str]] = []
    pillars = result.get("pillars", {})
    strength = result.get("strength") or {}
    pattern = result.get("pattern") or {}
    yong = result.get("yong_shen") or {}

    if pattern.get("name"):
        topics.append(_topic(
            "pattern", "格局", f"格局：{pattern['name']}",
            f"{pattern.get('basis', '')}（{pattern.get('school', '')}）",
        ))
    if strength.get("label"):
        topics.append(_topic(
            "strength", "身强弱", f"{strength['label']}，同党占比 {strength.get('self_side_percentage')}%",
            f"{strength.get('basis', '')}；{strength.get('rule', '')}",
        ))
    if yong.get("favorable"):
        fav = "、".join(f"{f['role']}{f['element']}" for f in yong["favorable"])
        unfav = "、".join(f"{f['role']}{f['element']}" for f in yong.get("unfavorable", []))
        topics.append(_topic("yong_shen", "喜忌", f"喜用{fav}，忌{unfav}", yong.get("note", "")))
    if yong.get("tiao_hou"):
        topics.append(_topic(
            "tiao_hou", "调候", f"调候参考：喜{yong['tiao_hou']['need']}",
            yong["tiao_hou"]["reason"],
        ))
    if yong.get("cong_ge"):
        topics.append(_topic(
            "cong_ge", "格局", f"{yong['cong_ge']['candidate']}格候选",
            yong["cong_ge"]["note"],
        ))

    branches = {k: pillars[k]["branch"] for k in PILLAR_LABELS if k in pillars}
    for a, b in BRANCH_CLASH:
        for ka, ba in branches.items():
            for kb, bb in branches.items():
                if ka < kb and ba == a and bb == b:
                    topics.append(_topic(
                        f"clash-{ka}-{kb}", "刑冲合", f"{PILLAR_LABELS[ka]}与{PILLAR_LABELS[kb]}地支相冲（{a}{b}）",
                        "地支六冲：子午、丑未、寅申、卯酉、辰戌、巳亥",
                    ))
    for a, b in BRANCH_HARMONY:
        for ka, ba in branches.items():
            for kb, bb in branches.items():
                if ka < kb and ba == a and bb == b:
                    topics.append(_topic(
                        f"harmony-{ka}-{kb}", "刑冲合", f"{PILLAR_LABELS[ka]}与{PILLAR_LABELS[kb]}地支相合（{a}{b}）",
                        "地支六合：子丑、寅亥、卯戌、辰酉、巳申、午未",
                    ))

    for item in result.get("shen_sha", []):
        topics.append(_topic(
            f"shensha-{item['name']}", "神煞", f"命带{item['name']}（{item.get('nature', '中性')}）",
            f"{item.get('basis', '')} · {item.get('branches', '')} · {item.get('school', '')}",
        ))

    day = pillars.get("day", {})
    if day.get("xun_kong"):
        topics.append(_topic("xun_kong", "空亡", f"日柱旬空：{day['xun_kong']}", "旬空为该柱天干所在旬中缺的两个地支"))

    ten = result.get("ten_gods", {})
    for key in ("year", "month", "hour"):
        if ten.get(key) and ten[key] != "日主":
            topics.append(_topic(
                f"tengod-{key}", "十神", f"{PILLAR_LABELS[key]}透{ten[key]}",
                f"{PILLAR_LABELS[key]}天干为{ten[key]}",
            ))

    da_yun = (result.get("luck_cycles") or {}).get("da_yun", [])
    if da_yun:
        first = da_yun[0]
        topics.append(_topic(
            "dayun", "大运", f"{first['start_year']} 年起第一步大运 {first['gan_zhi']}",
            f"起运 {result['luck_cycles'].get('start_year')} 年 "
            f"{result['luck_cycles'].get('start_month')} 个月，{result['luck_cycles'].get('direction')}",
        ))
    return topics


def ziwei_topics(result: dict[str, Any]) -> list[dict[str, str]]:
    topics: list[dict[str, str]] = []
    palaces = result.get("palaces", [])
    ming = next((p for p in palaces if p.get("name") == "命宫"), None)
    if ming:
        stars = "、".join(s["name"] for s in ming.get("majorStars", [])) or "无主星"
        topics.append(_topic(
            "ming_gong", "命宫", f"命宫{stars}坐{ming.get('earthlyBranch')}",
            f"命宫天干地支 {ming.get('heavenlyStem')}{ming.get('earthlyBranch')}",
        ))

    san = (result.get("san_fang_si_zheng") or {}).get("palaces", [])
    if san:
        detail = "；".join(
            f"{p['relation']}·{p['name']}：" + ("、".join(p["major_stars"]) or "无主星") for p in san
        )
        topics.append(_topic("san_fang", "三方四正", "命宫三方四正星曜组合", detail))

    for hua, stars in (result.get("si_hua") or {}).items():
        if not stars:
            continue
        palace = next(
            (p["name"] for p in palaces
             if any(s.get("mutagen") == hua for s in p.get("majorStars", []) + p.get("minorStars", []))),
            None,
        )
        topics.append(_topic(
            f"sihua-{hua}", "四化", f"化{hua}：{'、'.join(stars)}" + (f"（在{palace}）" if palace else ""),
            "四化为星曜随天干产生的变化",
        ))

    if result.get("soul") or result.get("body"):
        topics.append(_topic(
            "soul_body", "命主身主", f"命主{result.get('soul')}、身主{result.get('body')}",
            "命主与身主由命宫、身宫地支推得",
        ))

    dim = [
        f"{p['name']}：{s['name']}（{s.get('brightness')}）"
        for p in palaces for s in p.get("majorStars", [])
        if s.get("brightness") in ("陷", "不")
    ]
    if dim:
        topics.append(_topic("brightness", "庙旺利陷", f"{len(dim)} 处主星落陷", "；".join(dim)))

    if ming and ming.get("decadal"):
        rng = ming["decadal"].get("range", [])
        if rng:
            topics.append(_topic(
                "decadal", "大限", f"命宫大限 {rng[0]}–{rng[-1]} 岁",
                f"命宫大限区间 {rng}",
            ))
    return topics


def astrology_topics(result: dict[str, Any]) -> list[dict[str, str]]:
    topics: list[dict[str, str]] = []
    topics.append(_topic(
        "three_keys", "三主星",
        f"太阳{result.get('sun_sign')} · 月亮{result.get('moon_sign')} · 上升{result.get('ascendant_sign')}",
        "太阳、月亮、上升为占星三主星",
    ))

    dist = result.get("distributions") or {}
    if dist.get("dominant_element"):
        el = dist["elements"][dist["dominant_element"]]
        topics.append(_topic(
            "element", "元素分布", f"{dist['dominant_element']}象主导（{el['count']} 颗，{el['percentage']}%）",
            dist.get("basis", ""),
        ))
    if dist.get("dominant_modality"):
        md = dist["modalities"][dist["dominant_modality"]]
        topics.append(_topic(
            "modality", "模式分布", f"{dist['dominant_modality']}宫主导（{md['count']} 颗，{md['percentage']}%）",
            dist.get("basis", ""),
        ))

    aspects = result.get("aspects", [])
    if aspects:
        top = aspects[0]
        topics.append(_topic(
            "aspect", "相位", f"最强相位：{top['body_a_name']} {top['aspect_name']} {top['body_b_name']}",
            f"容差 {top['orb']}°，强度 {top['strength']}",
        ))

    saturn = next((p for p in result.get("planets", []) if p["body"] == "Saturn"), None)
    if saturn:
        topics.append(_topic(
            "saturn", "土星", f"土星在第{saturn['house']}宫{saturn['sign']}座",
            f"土星黄经 {saturn['longitude']}°，{'逆行' if saturn.get('is_retrograde') else '顺行'}",
        ))

    retro = [p["name_cn"] for p in result.get("planets", []) if p.get("is_retrograde")]
    if retro:
        topics.append(_topic("retrograde", "逆行", f"{len(retro)} 颗行星逆行", "、".join(retro)))
    return topics


BUILDERS = {"bazi": bazi_topics, "ziwei": ziwei_topics, "astrology": astrology_topics}


def build_topics(engine: str, result: dict[str, Any]) -> list[dict[str, str]]:
    builder = BUILDERS.get(engine)
    return builder(result) if builder else []
