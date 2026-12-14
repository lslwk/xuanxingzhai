"""每日 / 每月 / 年度运势接口。

运势基于已落库的命盘事实与规则化映射，不生成确定性预测。
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.utils import fail, get_owned_profile, ok
from backend.core.database import get_db
from backend.core.security import get_current_user
from backend.fortune.rules import (
    build_astrology_fortune,
    build_bazi_fortune,
    build_ziwei_fortune,
)
from backend.models import BaziChart, NatalChart, ZiweiChart, ZiweiPalace

router = APIRouter(prefix="/fortune", tags=["运势"])


def _period_label(period: str, target_date: date) -> str:
    if period == "daily":
        return target_date.isoformat()
    if period == "monthly":
        return target_date.strftime("%Y-%m")
    return str(target_date.year)


def _birth_year(chart) -> int | None:
    snapshot = chart.input_snapshot or {}
    raw = snapshot.get("birth_date") or snapshot.get("raw_date") or snapshot.get("solarDate")
    if not raw:
        return None
    try:
        return date.fromisoformat(str(raw)[:10]).year
    except ValueError:
        return None


@router.get("/{period}")
def get_fortune(
    period: str,
    profile_id: uuid.UUID,
    target_date: date | None = None,
    engine: str = "bazi",
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if period not in ("daily", "monthly", "yearly"):
        raise fail("period 只能为 daily/monthly/yearly", 400, 400)
    get_owned_profile(db, profile_id, user.id)
    target_date = target_date or datetime.now(timezone.utc).date()

    if engine == "bazi":
        chart = db.scalar(
            select(BaziChart).where(BaziChart.profile_id == profile_id, BaziChart.is_current.is_(True))
            .order_by(BaziChart.created_at.desc())
        )
        if not chart:
            raise fail("请先生成八字命盘", 404, 404)
        built = build_bazi_fortune(chart, period, target_date)
    elif engine == "ziwei":
        chart = db.scalar(
            select(ZiweiChart).where(ZiweiChart.profile_id == profile_id, ZiweiChart.is_current.is_(True))
            .order_by(ZiweiChart.created_at.desc())
        )
        if not chart:
            raise fail("请先生成紫微命盘", 404, 404)
        palaces = [
            p.detail for p in db.scalars(
                select(ZiweiPalace).where(ZiweiPalace.chart_id == chart.id)
            ).all()
        ]
        built = build_ziwei_fortune(chart, palaces, period, target_date, _birth_year(chart))
    elif engine == "astrology":
        chart = db.scalar(
            select(NatalChart).where(NatalChart.profile_id == profile_id, NatalChart.is_current.is_(True))
            .order_by(NatalChart.created_at.desc())
        )
        if not chart:
            raise fail("请先生成本命星盘", 404, 404)
        built = build_astrology_fortune(chart, period)
    else:
        raise fail("不支持的命理体系", 400, 400)

    return ok({
        "profile_id": str(profile_id), "engine": engine, "period": period,
        "label": _period_label(period, target_date),
        "headline": built["headline"],
        "facts": built["facts"],
        "guidance": built["guidance"],
        "disclaimer": "运势内容仅供娱乐与自我探索参考，不构成任何决策依据。",
        "rule_version": getattr(chart, "rule_version", None),
    })
