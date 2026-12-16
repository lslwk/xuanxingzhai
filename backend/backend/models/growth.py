"""裂变增长相关表：签到、推荐码、邀请记录。"""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base, TimestampMixin, uuid_pk


class CheckIn(Base, TimestampMixin):
    __tablename__ = "check_ins"
    __table_args__ = (UniqueConstraint("user_id", "check_date", name="uq_checkin_day"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    check_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    streak: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    reward_type: Mapped[str] = mapped_column(String(32), default="ai_credits", nullable=False)
    reward_amount: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class ReferralCode(Base, TimestampMixin):
    __tablename__ = "referral_codes"

    code: Mapped[str] = mapped_column(String(16), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)


class Invite(Base, TimestampMixin):
    __tablename__ = "invites"
    __table_args__ = (UniqueConstraint("invitee_user_id", name="uq_invite_invitee"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    inviter_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    invitee_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    code: Mapped[str] = mapped_column(String(16), nullable=False)
    reward_inviter: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reward_invitee: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
