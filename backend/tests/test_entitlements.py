"""权益校验与扣减测试。"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.database import SessionLocal
from backend.memberships.entitlements import (
    AI_ENTITLEMENT,
    REPORT_ENTITLEMENT,
    InsufficientEntitlement,
    active_membership,
    balance,
    consume,
    refund,
)
from backend.models import EntitlementTransaction, Membership, User

PREFIX = "/api/v1"
client = TestClient(app)


def _user() -> tuple[str, dict[str, str]]:
    email = f"ent_{uuid.uuid4().hex[:10]}@example.com"
    r = client.post(f"{PREFIX}/auth/register", json={
        "email": email, "password": "Test@12345", "accept_privacy_policy": True,
    })
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == email).first()
        return user.id, {"Authorization": f"Bearer {token}"}


def _grant(user_id, entitlement_type: str, amount: int) -> None:
    with SessionLocal() as db:
        db.add(EntitlementTransaction(
            user_id=user_id, entitlement_type=entitlement_type,
            change_type="grant", amount=amount, balance_after=amount,
        ))
        db.commit()


def test_balance_starts_at_zero_and_grant_accumulates() -> None:
    user_id, _ = _user()
    with SessionLocal() as db:
        assert balance(db, user_id, REPORT_ENTITLEMENT) == 0
        assert active_membership(db, user_id) is None
    _grant(user_id, REPORT_ENTITLEMENT, 2)
    with SessionLocal() as db:
        assert balance(db, user_id, REPORT_ENTITLEMENT) == 2


def test_consume_decrements_and_refund_restores() -> None:
    user_id, _ = _user()
    _grant(user_id, REPORT_ENTITLEMENT, 1)
    with SessionLocal() as db:
        assert consume(db, user_id, REPORT_ENTITLEMENT) == 0
        db.commit()
    with SessionLocal() as db:
        assert balance(db, user_id, REPORT_ENTITLEMENT) == 0
        assert refund(db, user_id, REPORT_ENTITLEMENT) == 1
        db.commit()
    with SessionLocal() as db:
        assert balance(db, user_id, REPORT_ENTITLEMENT) == 1


def test_consume_raises_when_insufficient() -> None:
    user_id, _ = _user()
    with SessionLocal() as db:
        try:
            consume(db, user_id, AI_ENTITLEMENT)
        except InsufficientEntitlement as exc:
            assert exc.entitlement_type == AI_ENTITLEMENT
            assert exc.balance == 0
        else:
            raise AssertionError("应当抛出 InsufficientEntitlement")


def test_membership_bypasses_consumption() -> None:
    """会员期内不扣次。"""
    user_id, _ = _user()
    with SessionLocal() as db:
        db.add(Membership(
            user_id=user_id, tier="premium", status="active",
            started_at=datetime.now(timezone.utc), expires_at=None,
        ))
        db.commit()
    with SessionLocal() as db:
        assert active_membership(db, user_id) is not None
        assert consume(db, user_id, REPORT_ENTITLEMENT) == 0
        db.commit()
    with SessionLocal() as db:
        assert balance(db, user_id, REPORT_ENTITLEMENT) == 0


def test_chat_message_requires_ai_credits() -> None:
    _, headers = _user()
    profile = client.post(f"{PREFIX}/profiles", headers=headers, json={
        "display_name": "权益测试", "gender": "male",
        "birth_data": {"birth_date": "1990-05-20", "birth_time": "12:00"},
    }).json()["data"]["id"]
    agents = client.get(f"{PREFIX}/agents").json()["data"]
    session = client.post(f"{PREFIX}/agents/sessions", headers=headers, json={
        "agent_code": agents[0]["code"], "profile_id": profile,
    })
    assert session.status_code == 201, session.text
    session_id = session.json()["data"]["id"]

    blocked = client.post(f"{PREFIX}/agents/sessions/{session_id}/messages",
                          headers=headers, json={"content": "今年事业如何？"})
    assert blocked.status_code == 402, blocked.text
    assert blocked.json()["code"] == 402
