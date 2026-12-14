"""个人命理档案与出生资料接口。"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.api.schemas import BirthDataInput, ProfileCreate, ProfileOut, ProfileUpdate
from backend.api.utils import fail, get_owned_profile, is_guest, ok
from backend.core.config import settings
from backend.core.database import get_db
from backend.core.security import get_current_user
from backend.models import Profile, ProfileBirthData

router = APIRouter(prefix="/profiles", tags=["命理档案"])


def _apply_birth_data(bd: ProfileBirthData, payload: BirthDataInput) -> None:
    bd.birth_date = payload.birth_date
    bd.birth_time = payload.birth_time
    bd.calendar_type = payload.calendar_type
    bd.is_leap_month = bool((payload.lunar_date or {}).get("is_leap", False))
    bd.birth_timezone = payload.birth_timezone
    bd.location_name = payload.location_name
    bd.longitude = payload.longitude
    bd.latitude = payload.latitude
    bd.time_accuracy = payload.time_accuracy
    bd.true_solar_time = payload.true_solar_time
    bd.zi_day_rule = payload.zi_day_rule
    bd.encrypted_payload = payload.model_dump(mode="json")


def _invalidate_charts(db: Session, profile_id: uuid.UUID) -> None:
    """修改出生资料后，旧命盘标记为非当前版本，保留历史关联。"""
    from backend.models import BaziChart, NatalChart, ZiweiChart

    for model in (BaziChart, ZiweiChart, NatalChart):
        for chart in db.scalars(select(model).where(model.profile_id == profile_id)):
            chart.is_current = False


@router.get("")
def list_profiles(user=Depends(get_current_user), db: Session = Depends(get_db)):
    profiles = db.scalars(
        select(Profile).where(
            Profile.owner_user_id == user.id,
            Profile.status != "deleted",
        ).order_by(Profile.is_primary.desc(), Profile.created_at)
    ).all()
    return ok([ProfileOut.model_validate(p) for p in profiles])


@router.post("", status_code=201)
def create_profile(payload: ProfileCreate, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if is_guest(user):
        count = db.scalar(
            select(func.count()).select_from(Profile).where(
                Profile.owner_user_id == user.id, Profile.status != "deleted"
            )
        )
        if count and count >= settings.guest_profile_limit:
            raise fail(
                f"游客最多暂存 {settings.guest_profile_limit} 个档案，注册后可创建更多并长期保存",
                settings.quota_exceeded_code, 403)
    profile = Profile(
        owner_user_id=user.id,
        display_name=payload.display_name,
        relationship_type=payload.relationship_type,
        gender=payload.gender,
        is_primary=payload.is_primary,
        visibility=payload.visibility,
        note=payload.note,
    )
    bd = ProfileBirthData(profile=profile)
    _apply_birth_data(bd, payload.birth_data)
    db.add(profile)
    db.add(bd)
    db.flush()
    if payload.is_primary:
        others = db.scalars(
            select(Profile).where(Profile.owner_user_id == user.id, Profile.id != profile.id)
        ).all()
        for other in others:
            other.is_primary = False
    db.commit()
    return ok(ProfileOut.model_validate(profile))


@router.get("/{profile_id}")
def get_profile(profile_id: uuid.UUID, user=Depends(get_current_user), db: Session = Depends(get_db)):
    profile = get_owned_profile(db, profile_id, user.id)
    return ok(ProfileOut.model_validate(profile))


@router.put("/{profile_id}")
def update_profile(
    profile_id: uuid.UUID,
    payload: ProfileUpdate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_owned_profile(db, profile_id, user.id)
    for field in ("display_name", "relationship_type", "gender", "is_primary", "visibility", "note"):
        value = getattr(payload, field)
        if value is not None:
            setattr(profile, field, value)
    if payload.birth_data is not None:
        if profile.birth_data is None:
            profile.birth_data = ProfileBirthData(profile_id=profile.id)
        _apply_birth_data(profile.birth_data, payload.birth_data)
        _invalidate_charts(db, profile.id)
    db.commit()
    db.refresh(profile)
    return ok(ProfileOut.model_validate(profile))


@router.delete("/{profile_id}")
def delete_profile(profile_id: uuid.UUID, user=Depends(get_current_user), db: Session = Depends(get_db)):
    profile = get_owned_profile(db, profile_id, user.id)
    profile.status = "deleted"
    db.commit()
    return ok({"id": str(profile_id), "deleted": True})


@router.get("/{profile_id}/charts")
def list_charts(profile_id: uuid.UUID, user=Depends(get_current_user), db: Session = Depends(get_db)):
    from backend.models import BaziChart, DivinationRecord, NatalChart, TarotSpread, ZiweiChart

    get_owned_profile(db, profile_id, user.id)
    result: dict[str, list] = {}
    for key, model in (("bazi", BaziChart), ("ziwei", ZiweiChart), ("astrology", NatalChart)):
        charts = db.scalars(
            select(model).where(model.profile_id == profile_id).order_by(model.created_at.desc()).limit(10)
        ).all()
        result[key] = [
            {
                "id": str(c.id),
                "rule_version": c.rule_version,
                "engine_version": c.engine_version,
                "is_current": c.is_current,
                "calculated_at": c.calculated_at.isoformat(),
                "summary": _chart_summary(key, c),
            }
            for c in charts
        ]

    records = db.scalars(
        select(DivinationRecord).where(
            DivinationRecord.user_id == user.id, DivinationRecord.profile_id == profile_id
        ).order_by(DivinationRecord.created_at.desc()).limit(10)
    ).all()
    result["tarot"] = [
        {
            "id": str(r.id),
            "question": r.question,
            "topic": r.topic,
            "rule_version": r.rule_version,
            "engine_version": r.engine_version,
            "calculated_at": r.created_at.isoformat(),
            "summary": (db.get(TarotSpread, r.spread_id).name_cn if r.spread_id else None),
        }
        for r in records
    ]
    return ok(result)


SCHOOL_LABELS = {"zhongzhou": "中州派", "sanhe": "三合派", "jieqi": "节气派"}
HOUSE_SYSTEM_LABELS = {
    "porphyry": "波菲里分宫制", "equal": "等宫制", "whole_sign": "整宫制",
}


def _chart_summary(engine: str, chart) -> str:
    if engine == "bazi":
        pillars = chart.pillars or {}
        return " ".join(pillars[k]["gan_zhi"] for k in ("year", "month", "day", "hour") if k in pillars)
    if engine == "ziwei":
        school = SCHOOL_LABELS.get(chart.school, chart.school)
        return f"{school} · 命宫{chart.ming_gong} · {chart.ju_shu}"
    system = HOUSE_SYSTEM_LABELS.get(chart.house_system, chart.house_system)
    return f"{system} · 太阳{chart.sun_sign} 上升{chart.ascendant_sign}"
