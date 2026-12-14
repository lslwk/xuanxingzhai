"""老黄历、节气与择日接口。

全部免费且无需注册：历法表数据属于公共知识，不涉及用户个人信息。
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Query

from backend.api.utils import fail, ok
from backend.calendar_service.almanac import PURPOSES, auspicious_days, day_detail

router = APIRouter(prefix="/calendar", tags=["黄历"])


@router.get("/day")
def get_day(target: date = Query(default_factory=date.today, alias="date")):
    return ok(day_detail(target))


@router.get("/purposes")
def list_purposes():
    return ok([{"code": code, "label": spec["label"]} for code, spec in PURPOSES.items()])


@router.get("/auspicious")
def get_auspicious(
    purpose: str = Query(..., description="用途代码，见 /calendar/purposes"),
    start: date = Query(default_factory=date.today),
    days: int = Query(90, ge=1, le=366),
):
    if purpose not in PURPOSES:
        raise fail("不支持的择日用途", 400, 400)
    results = auspicious_days(purpose, start, days)
    return ok({
        "purpose": purpose,
        "label": PURPOSES[purpose]["label"],
        "start": start.isoformat(),
        "end": (start + timedelta(days=days - 1)).isoformat(),
        "days": days,
        "count": len(results),
        "results": results,
    })
