"""裂变增长接口：每日签到、推荐码与邀请。"""

from __future__ import annotations

import hashlib
from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.utils import ok
from backend.core.database import get_db
from backend.core.security import get_current_user, require_registered
from backend.memberships.entitlements import AI_ENTITLEMENT, REPORT_ENTITLEMENT, balance, grant
from backend.models import CheckIn, Invite, ReferralCode

router = APIRouter(prefix="/growth", tags=["增长"])

CHECKIN_REWARD = 1          # 每日签到 +1 次数
SEVEN_DAY_BONUS = 3         # 连续 7 天额外 +3
INVITE_REWARD_INVITER = 5   # 邀请人 +5
INVITE_REWARD_INVITEE = 3   # 被邀请人 +3


def _code_for(user_id) -> str:
    raw = hashlib.sha256(str(user_id).encode()).hexdigest().upper()
    return "X" + raw[:6]


def get_or_create_ref_code(db: Session, user_id) -> str:
    row = db.scalar(select(ReferralCode).where(ReferralCode.user_id == user_id))
    if row:
        return row.code
    code = _code_for(user_id)
    # 极小概率冲突时加盐重算
    salt = 0
    while db.scalar(select(ReferralCode).where(ReferralCode.code == code)):
        salt += 1
        code = "X" + hashlib.sha256(f"{user_id}:{salt}".encode()).hexdigest().upper()[:6]
    db.add(ReferralCode(code=code, user_id=user_id))
    db.flush()
    return code


def _current_streak(db: Session, user_id) -> int:
    rows = db.scalars(
        select(CheckIn).where(CheckIn.user_id == user_id).order_by(CheckIn.check_date.desc()).limit(60)
    ).all()
    if not rows:
        return 0
    days = {r.check_date for r in rows}
    streak = 0
    cur = date.today()
    while cur in days:
        streak += 1
        cur -= timedelta(days=1)
    return streak


@router.get("/status")
def growth_status(user=Depends(get_current_user), db: Session = Depends(get_db)):
    today = date.today()
    checked = db.scalar(select(CheckIn).where(CheckIn.user_id == user.id, CheckIn.check_date == today)) is not None
    guest = bool(getattr(user, "is_guest", False))
    code = None if guest else get_or_create_ref_code(db, user.id)
    invited_count = len(db.scalars(select(Invite).where(Invite.inviter_user_id == user.id)).all()) if not guest else 0
    db.commit()
    return ok({
        "checked_today": checked,
        "streak": _current_streak(db, user.id),
        "is_guest": guest,
        "invite_code": code,
        "invited_count": invited_count,
        "ai_credits": balance(db, user.id, AI_ENTITLEMENT),
        "report_unlock": balance(db, user.id, REPORT_ENTITLEMENT),
    })


@router.post("/checkin")
def checkin(user=Depends(get_current_user), db: Session = Depends(get_db)):
    today = date.today()
    exists = db.scalar(select(CheckIn).where(CheckIn.user_id == user.id, CheckIn.check_date == today))
    if exists:
        return ok({"already": True, "streak": _current_streak(db, user.id), "reward": 0,
                   "ai_credits": balance(db, user.id, AI_ENTITLEMENT)})
    yesterday = today - timedelta(days=1)
    prev = db.scalar(select(CheckIn).where(CheckIn.user_id == user.id, CheckIn.check_date == yesterday))
    streak = (prev.streak + 1) if prev else 1
    reward = CHECKIN_REWARD + (SEVEN_DAY_BONUS if streak % 7 == 0 else 0)
    db.add(CheckIn(user_id=user.id, check_date=today, streak=streak,
                   reward_type=AI_ENTITLEMENT, reward_amount=reward))
    grant(db, user.id, AI_ENTITLEMENT, reward,
          idempotency_key=f"checkin:{user.id}:{today.isoformat()}", note=f"签到第{streak}天")
    db.commit()
    return ok({"already": False, "streak": streak, "reward": reward,
               "ai_credits": balance(db, user.id, AI_ENTITLEMENT)})


@router.get("/invite")
def my_invite(user=Depends(require_registered), db: Session = Depends(get_db)):
    code = get_or_create_ref_code(db, user.id)
    rows = db.scalars(select(Invite).where(Invite.inviter_user_id == user.id).order_by(Invite.created_at.desc())).all()
    db.commit()
    return ok({
        "code": code,
        "count": len(rows),
        "invite_url_hint": f"注册时填写邀请码 {code}",
        "invited": [{"at": r.created_at.isoformat(), "reward": r.reward_inviter} for r in rows],
    })


def apply_invite(db: Session, new_user, code: str | None) -> None:
    """注册成功后核销邀请码，双方发放奖励。"""
    if not code:
        return
    row = db.scalar(select(ReferralCode).where(ReferralCode.code == code.strip().upper()))
    if not row or row.user_id == new_user.id:
        return
    if db.scalar(select(Invite).where(Invite.invitee_user_id == new_user.id)):
        return
    db.add(Invite(inviter_user_id=row.user_id, invitee_user_id=new_user.id, code=row.code,
                  reward_inviter=INVITE_REWARD_INVITER, reward_invitee=INVITE_REWARD_INVITEE))
    grant(db, row.user_id, AI_ENTITLEMENT, INVITE_REWARD_INVITER,
          idempotency_key=f"invite-inviter:{new_user.id}", note="邀请奖励")
    grant(db, new_user.id, AI_ENTITLEMENT, INVITE_REWARD_INVITEE,
          idempotency_key=f"invite-invitee:{new_user.id}", note="受邀奖励")
