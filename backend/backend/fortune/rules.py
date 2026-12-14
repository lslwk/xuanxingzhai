"""运势规则化映射。

只读取已落库的命盘事实，按固定规则生成结构化提示；不调用大模型，不产生确定性预测。
"""

from __future__ import annotations

from datetime import date
from typing import Any

TEN_GOD_THEMES: dict[str, tuple[str, str]] = {
    "比肩": ("自主与同侪", "同类力量增强，适合按自己的节奏推进，同时留意合作中的分工边界。"),
    "劫财": ("竞争与协作", "外部竞争与协作并存，宜把资源放在能累积的地方，避免意气用事。"),
    "食神": ("积累与表达", "适合打磨作品与长期积累，节奏放缓反而更容易出成果。"),
    "伤官": ("突破与锋芒", "表达欲与突破欲增强，注意方式方法，避免因锋芒过盛消耗关系。"),
    "偏财": ("机会与流动", "机会偏多且流动快，宜先评估再投入，不把偶然当常态。"),
    "正财": ("稳定与务实", "重心落在可积累的实务上，按部就班比临时起意更有效。"),
    "七杀": ("压力与决断", "压力与责任偏重，宜把压力拆成可执行的步骤，必要时果断取舍。"),
    "正官": ("责任与秩序", "规则与责任被放大，守住秩序与承诺比追求速度更重要。"),
    "偏印": ("学习与独处", "适合研究与内省，但注意避免过度封闭，适度与外界交换信息。"),
    "正印": ("支持与成长", "容易获得支持与学习机会，宜把精力放在能力沉淀上。"),
}

ELEMENT_THEMES: dict[str, str] = {
    "木": "成长与规划",
    "火": "表达与行动",
    "土": "稳定与承载",
    "金": "决断与规则",
    "水": "流动与思考",
}

STAR_THEMES: dict[str, str] = {
    "紫微": "统筹与主导",
    "天机": "变化与策划",
    "太阳": "付出与影响力",
    "武曲": "执行与财帛",
    "天同": "平和与享受",
    "廉贞": "秩序与执着",
    "天府": "稳定与积累",
    "太阴": "内省与照顾",
    "贪狼": "探索与欲望",
    "巨门": "表达与质疑",
    "天相": "协调与辅佐",
    "天梁": "责任与庇护",
    "七杀": "独立与突破",
    "破军": "变革与重构",
}

PALACE_THEMES: dict[str, str] = {
    "命宫": "自我定位与整体格局",
    "兄弟": "同侪与近亲关系",
    "夫妻": "亲密关系与相处模式",
    "子女": "后辈与创造产出",
    "财帛": "资源与收支结构",
    "疾厄": "身体状态与压力承受",
    "迁移": "外部环境与变动",
    "奴仆": "人际网络与合作对象",
    "仆役": "人际网络与合作对象",
    "官禄": "事业职责与发展路径",
    "田宅": "居所与家庭根基",
    "福德": "内心状态与精神享受",
    "父母": "长辈、机构与文书往来",
}

MUTAGEN_THEMES: dict[str, str] = {
    "禄": "资源与顺遂",
    "权": "主导与推进",
    "科": "声名与学习",
    "忌": "执着与课题",
}

SIGN_THEMES: dict[str, str] = {
    "白羊": "直接与开创",
    "金牛": "稳定与感官",
    "双子": "信息与变化",
    "巨蟹": "照顾与归属",
    "狮子": "表达与主导",
    "处女": "精确与改良",
    "天秤": "平衡与关系",
    "天蝎": "深度与转化",
    "射手": "探索与意义",
    "摩羯": "目标与责任",
    "水瓶": "独立与愿景",
    "双鱼": "想象与共情",
}

HOUSE_SYSTEM_LABELS: dict[str, str] = {
    "porphyry": "波菲里分宫制",
    "equal": "等宫制",
    "whole_sign": "整宫制",
}

PERIOD_NOTES: dict[str, str] = {
    "daily": "今日宜聚焦一件可执行的小事，把结论落到具体动作上。",
    "monthly": "本月宜先定节奏再定目标，留出缓冲，不追求面面俱到。",
    "yearly": "本年主线由大运与流年共同决定，宜先看长期方向，再看短期机会。",
}


def _period_note(period: str) -> dict[str, str]:
    return {"title": "本期节奏", "body": PERIOD_NOTES.get(period, PERIOD_NOTES["daily"])}


def _fact(label: str, value: Any) -> dict[str, str]:
    return {"label": label, "value": str(value)}


def _ten_god_line(name: str | None) -> str:
    if not name:
        return ""
    theme = TEN_GOD_THEMES.get(name)
    if not theme:
        return ""
    return f"{name}主{theme[0]}：{theme[1]}"


def _current_dayun(da_yun: list[dict], year: int) -> dict | None:
    for d in da_yun:
        start, end = d.get("start_year"), d.get("end_year")
        if start is not None and end is not None and start <= year <= end:
            return d
    return da_yun[0] if da_yun else None


def _current_liu_nian(liu_nian: list[dict], year: int) -> dict | None:
    for x in liu_nian:
        if x.get("year") == year:
            return x
    return liu_nian[0] if liu_nian else None


def build_bazi_fortune(chart: Any, period: str, target: date) -> dict:
    elements = chart.five_elements or {}
    percentages: dict[str, float] = elements.get("percentages", {})
    day_element = elements.get("day_element") or ""
    day_stem = (chart.pillars or {}).get("day", {}).get("stem", "")
    self_pct = elements.get("self_side_percentage")
    strong = bool(elements.get("strong_tendency"))

    luck = chart.luck_cycles or {}
    dayun = _current_dayun(luck.get("da_yun", []), target.year)
    liunian = _current_liu_nian(luck.get("liu_nian", []), target.year)

    ranked = sorted(percentages.items(), key=lambda kv: kv[1], reverse=True)
    strongest = ranked[0] if ranked else None
    weakest = ranked[-1] if ranked else None

    facts: list[dict[str, str]] = []
    if day_stem:
        facts.append(_fact("日主", f"{day_stem}{day_element}"))
    if self_pct is not None:
        facts.append(_fact("强弱倾向", f"{'身强' if strong else '身弱'}（同类占比 {self_pct}%）"))
    if strongest:
        facts.append(_fact("最旺五行", f"{strongest[0]} {strongest[1]}%"))
    if weakest:
        facts.append(_fact("最弱五行", f"{weakest[0]} {weakest[1]}%"))
    if dayun:
        facts.append(_fact(
            "当前大运",
            f"{dayun.get('gan_zhi')}（{dayun.get('start_year')}–{dayun.get('end_year')}）"
            + (f" · {dayun['ten_god']}" if dayun.get("ten_god") else ""),
        ))
    if liunian:
        facts.append(_fact(
            "当前流年",
            f"{liunian.get('year')} {liunian.get('gan_zhi')}"
            + (f" · {liunian['ten_god']}" if liunian.get("ten_god") else ""),
        ))

    guidance: list[dict[str, str]] = []
    if self_pct is not None and day_stem:
        if strong:
            body = (f"日主{day_stem}{day_element}，同类占比 {self_pct}%，偏强。"
                    "能量充足时更宜把精力投向输出、协作与具体产出，而不是继续加码自我消耗。")
        else:
            body = (f"日主{day_stem}{day_element}，同类占比 {self_pct}%，偏弱。"
                    "宜先补足资源、借助他人与外部支持，再谈扩张与消耗。")
        guidance.append({"title": "强弱倾向", "body": body})

    if strongest and weakest:
        s_name, s_pct = strongest
        w_name, w_pct = weakest
        guidance.append({
            "title": "五行关注",
            "body": (f"{s_name}最旺（{s_pct}%），主{ELEMENT_THEMES.get(s_name, '该行')}，过旺时留意收束；"
                     f"{w_name}最弱（{w_pct}%），主{ELEMENT_THEMES.get(w_name, '该行')}，可作为日常关注方向。"),
        })

    themes = [t for t in (_ten_god_line(dayun.get("ten_god") if dayun else None),
                          _ten_god_line(liunian.get("ten_god") if liunian else None)) if t]
    if themes:
        guidance.append({"title": "阶段主题", "body": " ".join(themes)})

    guidance.append(_period_note(period))

    headline_parts = [p for p in [f"{day_stem}{day_element}日主" if day_stem else "",
                                  f"{dayun.get('gan_zhi')}大运" if dayun else "",
                                  f"{liunian.get('gan_zhi')}流年" if liunian else ""] if p]
    return {
        "headline": " · ".join(headline_parts) or "八字运势",
        "facts": facts,
        "guidance": guidance,
    }


def build_ziwei_fortune(chart: Any, palaces: list[dict], period: str, target: date, birth_year: int | None) -> dict:
    ming = next((p for p in palaces if p.get("name") == "命宫"), None)
    major = [s.get("name") for s in (ming or {}).get("majorStars", []) if s.get("name")]
    si_hua = chart.si_hua or {}
    da_xian = chart.da_xian or []

    age = target.year - birth_year if birth_year else None
    current = None
    if age is not None:
        for d in da_xian:
            rng = d.get("range") or []
            if len(rng) == 2 and rng[0] <= age <= rng[1]:
                current = d
                break
    if current is None and da_xian:
        current = da_xian[0]

    facts: list[dict[str, str]] = []
    if ming:
        facts.append(_fact("命宫", f"{ming.get('earthlyBranch')} · {'、'.join(major) or '无主星'}"))
    if chart.shen_gong:
        facts.append(_fact("身宫", chart.shen_gong))
    if chart.ju_shu:
        facts.append(_fact("五行局", chart.ju_shu))
    if si_hua:
        facts.append(_fact("四化", " · ".join(
            f"化{k} {'、'.join(v) if isinstance(v, list) else v}" for k, v in si_hua.items())))
    if current:
        rng = current.get("range") or []
        span = f"{rng[0]}–{rng[1]} 岁" if len(rng) == 2 else ""
        facts.append(_fact("当前大限", f"{current.get('name')}{'（' + span + '）' if span else ''}"))

    guidance: list[dict[str, str]] = []
    if ming:
        if major:
            themes = "；".join(f"{n}主{STAR_THEMES.get(n, '该星')} " .strip() for n in major)
            guidance.append({
                "title": "命宫主星",
                "body": f"命宫在{ming.get('earthlyBranch')}，主星为{'、'.join(major)}。{themes}。",
            })
        else:
            guidance.append({
                "title": "命宫主星",
                "body": f"命宫在{ming.get('earthlyBranch')}，本盘命宫无主星，需结合对宫与借星判断，本版本仅提示结构。",
            })

    ji = si_hua.get("忌")
    if ji:
        names = "、".join(ji) if isinstance(ji, list) else str(ji)
        guidance.append({
            "title": "化忌课题",
            "body": f"化忌在{names}，这一阶段的课题集中在{MUTAGEN_THEMES['忌']}上，宜看清执念再决定投入。",
        })

    if current:
        name = current.get("name", "")
        guidance.append({
            "title": "大限重点",
            "body": f"当前大限落在{name}，这一阶段的重点与{PALACE_THEMES.get(name, '该宫位')}相关。",
        })

    guidance.append(_period_note(period))

    headline_parts = [p for p in [f"命宫{ming.get('earthlyBranch')}" if ming else "",
                                  f"{current.get('name')}大限" if current else ""] if p]
    return {
        "headline": " · ".join(headline_parts) or "紫微运势",
        "facts": facts,
        "guidance": guidance,
    }


def build_astrology_fortune(chart: Any, period: str) -> dict:
    sun = chart.sun_sign or ""
    moon = chart.moon_sign or ""
    asc = chart.ascendant_sign or ""
    mc = chart.midheaven_sign or ""

    facts = [
        _fact("太阳", f"{sun}座"),
        _fact("月亮", f"{moon}座"),
        _fact("上升", f"{asc}座"),
        _fact("中天", f"{mc}座"),
        _fact("宫位制", HOUSE_SYSTEM_LABELS.get(chart.house_system or "", chart.house_system or "—")),
    ]

    guidance = [
        {"title": "核心驱动", "body": f"太阳在{sun}，核心驱动来自{SIGN_THEMES.get(sun, '该星座')}。"},
        {"title": "情绪需求", "body": f"月亮在{moon}，情绪安全感的来源与{SIGN_THEMES.get(moon, '该星座')}有关。"},
        {"title": "对外呈现", "body": f"上升在{asc}，对外呈现的方式偏向{SIGN_THEMES.get(asc, '该星座')}。"},
        {"title": "职业方向", "body": f"中天在{mc}，公开角色与{SIGN_THEMES.get(mc, '该星座')}相关。"},
        {"title": "解读边界", "body": "本命盘描述长期倾向；具体运势需要行运数据，本版本仅提供结构性提示。"},
        _period_note(period),
    ]

    return {
        "headline": f"{sun}太阳 · {moon}月亮 · {asc}上升",
        "facts": facts,
        "guidance": guidance,
    }
