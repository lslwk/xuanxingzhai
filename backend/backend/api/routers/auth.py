"""认证接口：注册、登录、当前用户。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import uuid

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.schemas import LoginRequest, RegisterRequest, TokenResponse, UserOut
from backend.api.utils import fail, ok
from backend.core.config import settings
from backend.core.database import blind_index, get_db
from backend.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
    hash_password,
    verify_password,
)
from backend.models import Consent, User, UserAuthIdentity, UserSetting
from backend.api.routers.growth import apply_invite

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/guest", response_model=TokenResponse)
def create_guest_session(db: Session = Depends(get_db)):
    """免注册游客会话：可浏览全站并免费使用排盘与塔罗，不收集邮箱与手机号。"""
    if not settings.guest_enabled:
        raise fail("游客模式未开放", 403, 403)
    user = User(
        nickname="知命游客",
        status="guest",
        is_guest=True,
        guest_expires_at=datetime.now(timezone.utc) + timedelta(days=settings.guest_ttl_days),
    )
    db.add(user)
    db.flush()
    db.add(UserAuthIdentity(
        user_id=user.id,
        provider="guest",
        provider_user_id=f"guest:{user.id}",
    ))
    db.add(UserSetting(user_id=user.id))
    db.add(Consent(
        user_id=user.id,
        consent_type="privacy_policy",
        version="1.0",
        granted=True,
        granted_at=datetime.now(timezone.utc),
        source="guest",
    ))
    db.commit()
    return TokenResponse(
        access_token=create_access_token(user.id, extra={"guest": True}),
        refresh_token=create_refresh_token(user.id),
        expires_in=settings.access_token_expire_minutes * 60,
        is_guest=True,
    )


def _adopt_guest(db: Session, guest_token: str | None) -> User | None:
    """把游客会话升级为正式账号，保留档案、命盘和抽牌记录。"""
    if not guest_token:
        return None
    try:
        payload = decode_token(guest_token)
        user = db.get(User, uuid.UUID(payload["sub"]))
    except Exception:  # noqa: BLE001 - 无效游客凭证不阻断注册
        return None
    return user if user and user.status == "guest" and payload.get("guest") else None


@router.post("/register", response_model=TokenResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = str(payload.email).lower()
    if db.scalar(select(User).where(User.email == email)):
        raise fail("该邮箱已注册", 409, 409)

    guest = _adopt_guest(db, payload.guest_token)
    if guest:
        user = guest
        user.email = email
        user.nickname = payload.nickname or user.nickname or email.split("@")[0]
        user.status = "active"
        user.is_guest = False
        user.guest_expires_at = None
        user.last_login_at = datetime.now(timezone.utc)
    else:
        user = User(
            email=email,
            nickname=payload.nickname or email.split("@")[0],
            status="active",
        )
        db.add(user)
    db.flush()

    db.add(UserAuthIdentity(
        user_id=user.id,
        provider="email",
        provider_user_id=email,
        password_hash=hash_password(payload.password),
        is_verified=False,
    ))
    if not db.scalar(select(UserSetting).where(UserSetting.user_id == user.id)):
        db.add(UserSetting(user_id=user.id))
    consent = db.scalar(
        select(Consent).where(Consent.user_id == user.id, Consent.consent_type == "privacy_policy")
    )
    if consent:
        consent.version = payload.privacy_policy_version
        consent.granted = True
        consent.source = "web"
        consent.granted_at = datetime.now(timezone.utc)
    else:
        db.add(Consent(
            user_id=user.id,
            consent_type="privacy_policy",
            version=payload.privacy_policy_version,
            granted=True,
            granted_at=datetime.now(timezone.utc),
            source="web",
        ))
    apply_invite(db, user, getattr(payload, "invite_code", None))
    db.commit()

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    email = str(payload.email).lower()
    user = db.scalar(select(User).where(User.email == email))
    identity = db.scalar(
        select(UserAuthIdentity).where(
            UserAuthIdentity.provider == "email",
            UserAuthIdentity.provider_user_id == email,
        )
    )
    if not user or not identity or not identity.password_hash:
        raise fail("邮箱或密码错误", 401, 401)
    if not verify_password(payload.password, identity.password_hash):
        raise fail("邮箱或密码错误", 401, 401)
    if user.status != "active":
        raise fail("账号不可用", 403, 403)

    user.last_login_at = datetime.now(timezone.utc)
    identity.last_used_at = user.last_login_at
    db.flush()

    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(token: str, db: Session = Depends(get_db)):
    payload = decode_token(token, expected_type="refresh")
    user = db.get(User, payload["sub"])
    if not user or user.status != "active":
        raise fail("账号不可用", 401, 401)
    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.get("/me", response_model=UserOut)
def me(user=Depends(get_current_user)):
    return user
