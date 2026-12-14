"""统一响应封装与通用工具。"""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.models import Profile, ProfileBirthData


def ok(data: Any = None, message: str = "ok") -> dict[str, Any]:
    return {"code": 0, "message": message, "data": data}


def fail(message: str, code: int = 400, status_code: int = 400) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message})


def is_guest(user: Any) -> bool:
    return getattr(user, "status", None) == "guest"


def get_owned_profile(db: Session, profile_id: Any, user_id: Any) -> Profile:
    profile = db.get(Profile, profile_id)
    if profile is None or profile.owner_user_id != user_id or profile.status == "deleted":
        raise fail("档案不存在或无权访问", 404, 404)
    return profile


def birth_data_to_engine(profile: Profile) -> dict[str, Any]:
    bd: ProfileBirthData | None = profile.birth_data
    if bd is None:
        raise fail("档案缺少出生资料", 400, 400)
    return {
        "birth_date": bd.birth_date,
        "birth_time": bd.birth_time,
        "calendar_type": bd.calendar_type,
        "lunar_date": {
            "year": bd.birth_date.year,
            "month": bd.birth_date.month,
            "day": bd.birth_date.day,
            "is_leap": bd.is_leap_month,
        } if bd.calendar_type == "lunar" else None,
        "birth_timezone": bd.birth_timezone,
        "longitude": float(bd.longitude) if bd.longitude is not None else None,
        "latitude": float(bd.latitude) if bd.latitude is not None else None,
        "time_accuracy": bd.time_accuracy,
        "true_solar_time": bd.true_solar_time,
        "zi_day_rule": bd.zi_day_rule,
        "gender": profile.gender,
    }
