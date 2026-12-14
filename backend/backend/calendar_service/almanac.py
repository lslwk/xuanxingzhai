"""老黄历与择日服务。

计算内核为 lunar-python（6tail，MIT）。本模块只做规则化取数与筛选，
不生成吉凶判断结论：宜忌、冲煞、二十八宿、建除、吉神凶煞均为历法表数据。
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from lunar_python import Solar

# 择日用途：主关键词必须出现在「宜」中，且任一关键词都不得出现在「忌」中。
PURPOSES: dict[str, dict[str, Any]] = {
    "marriage": {"label": "嫁娶", "keywords": ["嫁娶", "纳采", "订盟", "问名"]},
    "move": {"label": "搬家入宅", "keywords": ["移徙", "入宅"]},
    "open": {"label": "开业开市", "keywords": ["开市", "立券", "交易"]},
    "build": {"label": "动土修造", "keywords": ["动土", "起基", "修造"]},
    "sacrifice": {"label": "祭祀祈福", "keywords": ["祭祀", "祈福"]},
    "travel": {"label": "出行", "keywords": ["出行"]},
    "bed": {"label": "安床", "keywords": ["安床"]},
    "wealth": {"label": "纳财", "keywords": ["纳财"]},
}


def _lunar(d: date):
    return Solar.fromYmd(d.year, d.month, d.day).getLunar()


def jie_qi_info(lunar) -> dict[str, Any]:
    prev, nxt = lunar.getPrevJieQi(), lunar.getNextJieQi()
    return {
        "current": prev.getName(),
        "current_date": prev.getSolar().toYmd(),
        "next": nxt.getName(),
        "next_date": nxt.getSolar().toYmd(),
    }


def day_detail(d: date) -> dict[str, Any]:
    """某一天的老黄历事实。"""
    lunar = _lunar(d)
    return {
        "date": d.isoformat(),
        "weekday": "一二三四五六日"[d.weekday()],
        "lunar": {
            "year": lunar.getYearInChinese(),
            "month": lunar.getMonthInChinese(),
            "day": lunar.getDayInChinese(),
            "zodiac": lunar.getYearShengXiao(),
        },
        "gan_zhi": {
            "year": lunar.getYearInGanZhi(),
            "month": lunar.getMonthInGanZhi(),
            "day": lunar.getDayInGanZhi(),
        },
        "na_yin": lunar.getDayNaYin(),
        "yi": lunar.getDayYi(),
        "ji": lunar.getDayJi(),
        "chong": {
            "branch": lunar.getDayChong(),
            "sheng_xiao": lunar.getDayChongShengXiao(),
            "desc": lunar.getDayChongDesc(),
            "gan": lunar.getDayChongGan(),
            "gan_tie": lunar.getDayChongGanTie(),
        },
        "sha": lunar.getDaySha(),
        "peng_zu": [lunar.getPengZuGan(), lunar.getPengZuZhi()],
        "xiu": {
            "name": lunar.getXiu(),
            "luck": lunar.getXiuLuck(),
            "song": lunar.getXiuSong(),
        },
        "zhi_xing": lunar.getZhiXing(),
        "ji_shen": lunar.getDayJiShen(),
        "xiong_sha": lunar.getDayXiongSha(),
        "tian_shen": {
            "name": lunar.getDayTianShen(),
            "type": lunar.getDayTianShenType(),
            "luck": lunar.getDayTianShenLuck(),
        },
        "wu_hou": lunar.getWuHou(),
        "shu_jiu": lunar.getShuJiu(),
        "positions": {
            "fu": lunar.getDayPositionFuDesc(),
            "yin_gui": lunar.getDayPositionYinGuiDesc(),
        },
        "jie_qi": jie_qi_info(lunar),
    }


def auspicious_days(purpose: str, start: date, days: int) -> list[dict[str, Any]]:
    """按用途筛吉日：主关键词在「宜」中，且全部关键词都不在「忌」中。"""
    spec = PURPOSES[purpose]
    keywords: list[str] = spec["keywords"]
    found: list[dict[str, Any]] = []
    for offset in range(days):
        d = start + timedelta(days=offset)
        lunar = _lunar(d)
        yi, ji = lunar.getDayYi(), lunar.getDayJi()
        if keywords[0] not in yi or any(k in ji for k in keywords):
            continue
        found.append({
            "date": d.isoformat(),
            "weekday": "一二三四五六日"[d.weekday()],
            "lunar": f"{lunar.getMonthInChinese()}月{lunar.getDayInChinese()}",
            "gan_zhi": lunar.getDayInGanZhi(),
            "na_yin": lunar.getDayNaYin(),
            "yi": yi,
            "chong_sheng_xiao": lunar.getDayChongShengXiao(),
            "xiu": lunar.getXiu(),
            "xiu_luck": lunar.getXiuLuck(),
            "zhi_xing": lunar.getZhiXing(),
            "tian_shen_luck": lunar.getDayTianShenLuck(),
        })
    return found
