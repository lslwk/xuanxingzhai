"""账户设置与个人信息导出 / 删除。"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.utils import fail, ok
from backend.core.database import get_db
from backend.core.security import require_registered
from backend.models import (
    AuditLog,
    BaziChart,
    ChatMessage,
    ChatSession,
    NatalChart,
    Order,
    Profile,
    DivinationRecord,
    User,
    UserAuthIdentity,
    UserSetting,
    ZiweiChart,
)

router = APIRouter(prefix="/account", tags=["账户"])


class SettingsUpdate(BaseModel):
    default_calendar_type: str | None = Field(default=None, pattern="^(gregorian|lunar)$")
    default_true_solar_time: bool | None = None
    default_zi_day_rule: str | None = Field(default=None, pattern="^(zi_chu|zi_zheng)$")
    default_ziwei_school: str | None = Field(default=None, pattern="^(zhongzhou|sanhe|jieqi)$")
    memory_enabled: bool | None = None
    marketing_opt_in: bool | None = None


def _get_settings(db: Session, user: User) -> UserSetting:
    setting = db.scalar(select(UserSetting).where(UserSetting.user_id == user.id))
    if setting is None:
        setting = UserSetting(user_id=user.id)
        db.add(setting)
        db.flush()
    return setting


def _settings_out(s: UserSetting) -> dict:
    return {
        "default_calendar_type": s.default_calendar_type,
        "default_true_solar_time": s.default_true_solar_time,
        "default_zi_day_rule": s.default_zi_day_rule,
        "default_ziwei_school": s.default_ziwei_school,
        "memory_enabled": s.memory_enabled,
        "marketing_opt_in": s.marketing_opt_in,
    }


@router.get("/settings")
def read_settings(user=Depends(require_registered), db: Session = Depends(get_db)):
    return ok(_settings_out(_get_settings(db, user)))


@router.put("/settings")
def update_settings(
    payload: SettingsUpdate,
    user=Depends(require_registered),
    db: Session = Depends(get_db),
):
    setting = _get_settings(db, user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(setting, field, value)
    db.commit()
    return ok(_settings_out(setting))


@router.get("/export")
def export_account(user=Depends(require_registered), db: Session = Depends(get_db)):
    profiles = db.scalars(select(Profile).where(Profile.owner_user_id == user.id)).all()
    profile_ids = [p.id for p in profiles]

    def _charts(model):
        if not profile_ids:
            return []
        rows = db.scalars(
            select(model).where(model.profile_id.in_(profile_ids)).order_by(model.created_at.desc())
        ).all()
        return [{
            "id": str(c.id), "profile_id": str(c.profile_id),
            "rule_version": c.rule_version, "engine_version": c.engine_version,
            "calculated_at": c.calculated_at.isoformat(),
        } for c in rows]

    sessions = db.scalars(select(ChatSession).where(ChatSession.user_id == user.id)).all()
    session_ids = [s.id for s in sessions]
    messages = db.scalars(
        select(ChatMessage).where(ChatMessage.session_id.in_(session_ids))
    ).all() if session_ids else []

    orders = db.scalars(select(Order).where(Order.user_id == user.id)).all()
    tarot = db.scalars(
        select(DivinationRecord).where(DivinationRecord.user_id == user.id)
        .order_by(DivinationRecord.created_at.desc())
    ).all()

    db.add(AuditLog(
        actor_user_id=user.id, action="privacy.export", target_type="user", target_id=str(user.id),
        detail={"profile_count": len(profiles)}, created_at=datetime.now(timezone.utc),
    ))
    db.commit()

    return ok({
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "user": {
            "id": str(user.id), "email": user.email, "nickname": user.nickname,
            "status": user.status, "created_at": user.created_at.isoformat(),
        },
        "profiles": [{
            "id": str(p.id), "display_name": p.display_name, "gender": p.gender,
            "relationship_type": p.relationship_type, "status": p.status,
            "birth_data": {
                "birth_date": p.birth_data.birth_date.isoformat() if p.birth_data else None,
                "birth_time": p.birth_data.birth_time.isoformat() if p.birth_data and p.birth_data.birth_time else None,
                "birth_timezone": p.birth_data.birth_timezone if p.birth_data else None,
                "location_name": p.birth_data.location_name if p.birth_data else None,
                "time_accuracy": p.birth_data.time_accuracy if p.birth_data else None,
            },
        } for p in profiles],
        "charts": {
            "bazi": _charts(BaziChart),
            "ziwei": _charts(ZiweiChart),
            "astrology": _charts(NatalChart),
        },
        "tarot_records": [{
            "id": str(t.id), "topic": t.topic, "question": t.question,
            "rule_version": t.rule_version, "created_at": t.created_at.isoformat(),
        } for t in tarot],
        "chat_sessions": [{
            "id": str(s.id), "title": s.title, "created_at": s.created_at.isoformat(),
            "messages": [{
                "role": m.role, "content": m.content, "created_at": m.created_at.isoformat(),
            } for m in messages if m.session_id == s.id],
        } for s in sessions],
        "orders": [{
            "order_no": o.order_no, "subject": o.subject,
            "amount_cny": str(o.amount_cny), "payable_cny": str(o.payable_cny),
            "status": o.status, "created_at": o.created_at.isoformat(),
        } for o in orders],
    })


@router.post("/delete")
def delete_account(
    user=Depends(require_registered),
    db: Session = Depends(get_db),
):
    """注销并匿名化账号：阻断登录、清除身份标识、归档档案，交易流水按合规要求保留。"""
    if user.is_admin:
        raise fail("管理员账号不可自助注销", 400, 400)

    for identity in db.scalars(select(UserAuthIdentity).where(UserAuthIdentity.user_id == user.id)).all():
        db.delete(identity)
    for profile in db.scalars(select(Profile).where(Profile.owner_user_id == user.id)).all():
        profile.status = "deleted"
        profile.display_name = "已注销用户"
        if profile.birth_data:
            db.delete(profile.birth_data)

    user.email = None
    user.phone = None
    user.phone_index = None
    user.nickname = "已注销用户"
    user.avatar_url = None
    user.status = "deleted"

    db.add(AuditLog(
        actor_user_id=user.id, action="privacy.delete_account", target_type="user",
        target_id=str(user.id), detail={"anonymized": True},
        created_at=datetime.now(timezone.utc),
    ))
    db.commit()
    return ok({"status": "deleted"})
