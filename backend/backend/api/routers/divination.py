"""每日灵签（佛卡）接口。"""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query

from backend.api.utils import ok
from backend.core.security import get_current_user
from backend.fortune.ka import draw_today

router = APIRouter(prefix="/divination", tags=["灵签"])


@router.get("/ka")
def get_ka(day: date | None = Query(default=None), user=Depends(get_current_user)):
    """每日一签：同一用户当天固定，跨日更换。"""
    return ok(draw_today(str(user.id), day))
