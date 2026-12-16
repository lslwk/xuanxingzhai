"""权益校验与扣减。

权益流水是唯一账本：某类型余额 = 该用户该类型全部流水 amount 之和。
会员有效期内不扣次，直接放行。扣减与退款都写流水，可对账。
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models import EntitlementTransaction, Membership

REPORT_ENTITLEMENT = "report_unlock"
AI_ENTITLEMENT = "ai_credits"

def _bypass() -> bool:
    import os
    return os.getenv("PAYWALL_BYPASS", "").lower() in ("1", "true", "yes")


class InsufficientEntitlement(Exception):
    """权益不足，调用方应转为可购买提示。"""

    def __init__(self, entitlement_type: str, balance: int, required: int = 1):
        super().__init__(f"{entitlement_type} 余额 {balance}，需要 {required}")
        self.entitlement_type = entitlement_type
        self.balance = balance
        self.required = required


def _as_utc(value: datetime | None) -> datetime | None:
    return value.replace(tzinfo=timezone.utc) if value and value.tzinfo is None else value


def balance(db: Session, user_id: uuid.UUID, entitlement_type: str) -> int:
    if _bypass():
        return 999999
    total = db.scalar(
        select(func.coalesce(func.sum(EntitlementTransaction.amount), 0)).where(
            EntitlementTransaction.user_id == user_id,
            EntitlementTransaction.entitlement_type == entitlement_type,
        )
    )
    return int(total or 0)


def active_membership(db: Session, user_id: uuid.UUID) -> Membership | None:
    if _bypass():
        return Membership(id=uuid.uuid4(), user_id=user_id, tier="premium", status="active",
                          started_at=datetime.now(timezone.utc), expires_at=None, auto_renew=False)
    rows = db.scalars(
        select(Membership)
        .where(Membership.user_id == user_id, Membership.status == "active")
        .order_by(Membership.created_at.desc())
    ).all()
    now = datetime.now(timezone.utc)
    for row in rows:
        if row.expires_at is None or _as_utc(row.expires_at) > now:
            return row
    return None


def has_entitlement(db: Session, user_id: uuid.UUID, entitlement_type: str) -> bool:
    return active_membership(db, user_id) is not None or balance(db, user_id, entitlement_type) > 0


def consume(
    db: Session,
    user_id: uuid.UUID,
    entitlement_type: str,
    *,
    amount: int = 1,
    report_id: uuid.UUID | None = None,
    idempotency_key: str | None = None,
    note: str | None = None,
) -> int:
    """扣减权益并返回扣后余额。会员有效期内不扣，直接返回当前余额。"""
    if active_membership(db, user_id) is not None:
        return balance(db, user_id, entitlement_type)
    current = balance(db, user_id, entitlement_type)
    if current < amount:
        raise InsufficientEntitlement(entitlement_type, current, amount)
    db.add(EntitlementTransaction(
        user_id=user_id, entitlement_type=entitlement_type, change_type="consume",
        amount=-amount, balance_after=current - amount, report_id=report_id,
        idempotency_key=idempotency_key, note=note,
    ))
    return current - amount


def refund(
    db: Session,
    user_id: uuid.UUID,
    entitlement_type: str,
    *,
    amount: int = 1,
    report_id: uuid.UUID | None = None,
    idempotency_key: str | None = None,
    note: str | None = None,
) -> int:
    """退回权益并返回退后余额。"""
    current = balance(db, user_id, entitlement_type)
    db.add(EntitlementTransaction(
        user_id=user_id, entitlement_type=entitlement_type, change_type="refund",
        amount=amount, balance_after=current + amount, report_id=report_id,
        idempotency_key=idempotency_key, note=note,
    ))
    return current + amount


def grant(
    db: Session,
    user_id: uuid.UUID,
    entitlement_type: str,
    amount: int,
    *,
    idempotency_key: str | None = None,
    note: str | None = None,
) -> int:
    """发放权益（签到/邀请/活动奖励）并返回发放后余额。"""
    current = balance(db, user_id, entitlement_type)
    db.add(EntitlementTransaction(
        user_id=user_id, entitlement_type=entitlement_type, change_type="grant",
        amount=amount, balance_after=current + amount,
        idempotency_key=idempotency_key, note=note,
    ))
    return current + amount
