"""个人命理档案、出生资料与访问授权。"""

from __future__ import annotations

import uuid
from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.core.database import (
    Base,
    EncryptedDate,
    EncryptedJSON,
    EncryptedTime,
    TimestampMixin,
    uuid_pk,
)


class Profile(Base, TimestampMixin):
    """个人命理档案：一个用户可有多个档案（本人/伴侣/其他被授权人）。"""

    __tablename__ = "profiles"
    __table_args__ = (Index("ix_profiles_owner_created", "owner_user_id", "created_at"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    owner_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    display_name: Mapped[str] = mapped_column(String(64), nullable=False)
    relationship_type: Mapped[str] = mapped_column(String(16), default="self")  # self/partner/other
    gender: Mapped[str] = mapped_column(String(16), default="unknown")  # male/female/unknown
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    visibility: Mapped[str] = mapped_column(String(16), default="private")  # private/shared
    status: Mapped[str] = mapped_column(String(16), default="active")  # active/archived/deleted
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    owner: Mapped["User"] = relationship("User", back_populates="profiles")  # noqa: F821
    birth_data: Mapped["ProfileBirthData | None"] = relationship(
        back_populates="profile", uselist=False, cascade="all, delete-orphan"
    )


class ProfileBirthData(Base, TimestampMixin):
    """出生资料：敏感数据，字段加密存储，独立权限管理。"""

    __tablename__ = "profile_birth_data"

    id: Mapped[uuid.UUID] = uuid_pk()
    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    birth_date: Mapped[date] = mapped_column(EncryptedDate(32), nullable=False)
    birth_time: Mapped[time | None] = mapped_column(EncryptedTime(16), nullable=True)
    calendar_type: Mapped[str] = mapped_column(String(16), default="gregorian")  # gregorian/lunar
    is_leap_month: Mapped[bool] = mapped_column(Boolean, default=False)
    birth_timezone: Mapped[str] = mapped_column(String(64), default="Asia/Shanghai")
    birth_location_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    location_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    time_accuracy: Mapped[str] = mapped_column(String(16), default="exact")  # exact/estimated/unknown
    true_solar_time: Mapped[bool] = mapped_column(Boolean, default=False)
    zi_day_rule: Mapped[str] = mapped_column(String(16), default="zi_chu")  # zi_chu/zi_zheng
    encrypted_payload: Mapped[dict | None] = mapped_column(EncryptedJSON, nullable=True)

    profile: Mapped["Profile"] = relationship(back_populates="birth_data")


class ProfileAccessGrant(Base, TimestampMixin):
    """档案访问授权：A 创建 B 的档案不等于获得 B 的完整信息与历史报告。"""

    __tablename__ = "profile_access_grants"
    __table_args__ = (
        UniqueConstraint("profile_id", "grantee_user_id", "scope", name="uq_grant_profile_grantee_scope"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    grantor_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    grantee_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    # birth_data / charts / reports / chat — 细粒度授权范围
    scope: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending")  # pending/active/revoked/expired
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    granted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
