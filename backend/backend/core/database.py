"""数据库基础设施。

设计原则（对应 PRD 5.1）：
- PostgreSQL 为主库；SQLite 仅用于本地免 Docker 开发，模型保持可移植。
- UUID 主键、created_at / updated_at、软删除或状态管理。
- JSONB 用于扩展结构（PostgreSQL 下使用 JSONB，SQLite 退化为 JSON）。
- 敏感字段使用 EncryptedString / EncryptedJSON 透明加密。
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import uuid
from datetime import date, datetime, time, timezone
from typing import Any, Iterator

from cryptography.fernet import Fernet
from sqlalchemy import (
    JSON,
    DateTime,
    LargeBinary,
    MetaData,
    String,
    TypeDecorator,
    create_engine,
    event,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.config import settings

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata = MetaData(naming_convention=NAMING_CONVENTION)

#: 可移植 JSON 类型：PostgreSQL 用 JSONB，其他方言用 JSON
JSONVariant = JSON().with_variant(JSONB, "postgresql")


class Base(DeclarativeBase):
    metadata = metadata


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


def uuid_pk() -> Mapped[uuid.UUID]:
    from sqlalchemy import Uuid

    return mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)


# ---------------------------------------------------------------------------
# 加密
# ---------------------------------------------------------------------------

_fernet: Fernet | None = None


def _get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        key = settings.encryption_key
        if not key:
            # 开发环境：基于 JWT_SECRET 派生固定密钥，保证重启后仍可解密
            digest = hashlib.sha256(settings.jwt_secret.encode("utf-8")).digest()
            key = base64.urlsafe_b64encode(digest).decode("ascii")
        _fernet = Fernet(key.encode("ascii") if isinstance(key, str) else key)
    return _fernet


class EncryptedString(TypeDecorator):
    """透明加密的字符串字段（AES-128-CBC + HMAC，Fernet）。

    密文以 base64 文本存储，便于跨 PostgreSQL / SQLite 迁移。
    """

    impl = String
    cache_ok = True

    def process_bind_param(self, value: Any, dialect: Any) -> str | None:
        if value is None:
            return None
        token = _get_fernet().encrypt(str(value).encode("utf-8"))
        return token.decode("ascii")

    def process_result_value(self, value: Any, dialect: Any) -> str | None:
        if value is None:
            return None
        return _get_fernet().decrypt(value.encode("ascii")).decode("utf-8")


class EncryptedDate(TypeDecorator):
    """加密的日期字段（ISO 8601 文本密文）。"""

    impl = String
    cache_ok = True

    def process_bind_param(self, value: Any, dialect: Any) -> str | None:
        if value is None:
            return None
        if isinstance(value, datetime):
            value = value.date()
        text = value.isoformat() if hasattr(value, "isoformat") else str(value)
        return _get_fernet().encrypt(text.encode("utf-8")).decode("ascii")

    def process_result_value(self, value: Any, dialect: Any) -> Any:
        if value is None:
            return None
        text = _get_fernet().decrypt(value.encode("ascii")).decode("utf-8")
        return date.fromisoformat(text)


class EncryptedTime(TypeDecorator):
    """加密的时间字段（ISO 8601 文本密文）。"""

    impl = String
    cache_ok = True

    def process_bind_param(self, value: Any, dialect: Any) -> str | None:
        if value is None:
            return None
        text = value.isoformat() if hasattr(value, "isoformat") else str(value)
        return _get_fernet().encrypt(text.encode("utf-8")).decode("ascii")

    def process_result_value(self, value: Any, dialect: Any) -> Any:
        if value is None:
            return None
        text = _get_fernet().decrypt(value.encode("ascii")).decode("utf-8")
        return time.fromisoformat(text)


class EncryptedJSON(TypeDecorator):
    """透明加密的 JSON 结构，用于出生资料等敏感快照。"""

    impl = LargeBinary
    cache_ok = True

    def process_bind_param(self, value: Any, dialect: Any) -> bytes | None:
        if value is None:
            return None
        raw = json.dumps(value, ensure_ascii=False, default=str).encode("utf-8")
        return _get_fernet().encrypt(raw)

    def process_result_value(self, value: Any, dialect: Any) -> Any:
        if value is None:
            return None
        raw = _get_fernet().decrypt(bytes(value))
        return json.loads(raw.decode("utf-8"))


def blind_index(value: str) -> str:
    """盲索引：用于手机号等需要唯一约束但又不能明文存储的字段。"""
    return hmac.new(
        settings.blind_index_key.encode("utf-8"),
        value.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


# ---------------------------------------------------------------------------
# 引擎与会话
# ---------------------------------------------------------------------------

_engine_kwargs: dict[str, Any] = {"pool_pre_ping": True, "future": True}
if settings.is_sqlite:
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
    if ":memory:" in settings.database_url:
        _engine_kwargs["poolclass"] = StaticPool

engine = create_engine(settings.database_url, **_engine_kwargs)

if settings.is_sqlite:

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection: Any, _record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI 依赖：每个请求一个会话。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
