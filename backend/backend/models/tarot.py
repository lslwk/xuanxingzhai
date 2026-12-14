"""塔罗：牌组、牌面、牌阵、抽牌记录。

随机抽牌必须由后端随机数生成并落库，历史抽牌不可在刷新后重新生成。
"""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base, JSONVariant, TimestampMixin, uuid_pk


class TarotDeck(Base, TimestampMixin):
    __tablename__ = "tarot_decks"

    id: Mapped[uuid.UUID] = uuid_pk()
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    card_count: Mapped[int] = mapped_column(Integer, default=78)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    license_note: Mapped[str | None] = mapped_column(Text, nullable=True)


class TarotCard(Base):
    __tablename__ = "tarot_cards"
    __table_args__ = (
        UniqueConstraint("deck_id", "card_index", name="uq_tarot_card_index"),
        Index("ix_tarot_cards_deck", "deck_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    deck_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tarot_decks.id", ondelete="CASCADE"), nullable=False
    )
    card_index: Mapped[int] = mapped_column(Integer, nullable=False)
    name_cn: Mapped[str] = mapped_column(String(64), nullable=False)
    name_en: Mapped[str] = mapped_column(String(64), nullable=False)
    arcana: Mapped[str] = mapped_column(String(16), nullable=False)  # major/minor
    suit: Mapped[str | None] = mapped_column(String(16), nullable=True)  # wands/cups/swords/pentacles
    rank: Mapped[str | None] = mapped_column(String(16), nullable=True)
    upright_keywords: Mapped[dict] = mapped_column(JSONVariant, default=list)
    reversed_keywords: Mapped[dict] = mapped_column(JSONVariant, default=list)
    upright_meaning: Mapped[str] = mapped_column(Text, nullable=False)
    reversed_meaning: Mapped[str] = mapped_column(Text, nullable=False)
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)


class TarotSpread(Base):
    __tablename__ = "tarot_spreads"

    id: Mapped[uuid.UUID] = uuid_pk()
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name_cn: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    card_count: Mapped[int] = mapped_column(Integer, nullable=False)
    positions: Mapped[dict] = mapped_column(JSONVariant, nullable=False)  # [{index,name,meaning}]
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class DivinationRecord(Base, TimestampMixin):
    __tablename__ = "divination_records"
    __table_args__ = (Index("ix_divination_user_created", "user_id", "created_at"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    profile_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True
    )
    deck_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tarot_decks.id"), nullable=False)
    spread_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tarot_spreads.id"), nullable=False)
    topic: Mapped[str] = mapped_column(String(32), default="general")
    question: Mapped[str] = mapped_column(Text, nullable=False)
    rng_algorithm: Mapped[str] = mapped_column(String(32), default="secrets.SystemRandom")
    rng_seed_fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rule_version: Mapped[str] = mapped_column(String(32), nullable=False)
    engine_version: Mapped[str] = mapped_column(String(32), nullable=False)


class DivinationCardDraw(Base):
    __tablename__ = "divination_card_draws"
    __table_args__ = (
        UniqueConstraint("record_id", "position_index", name="uq_draw_position"),
        Index("ix_divination_draws_record", "record_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    record_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("divination_records.id", ondelete="CASCADE"), nullable=False
    )
    position_index: Mapped[int] = mapped_column(Integer, nullable=False)
    position_name: Mapped[str] = mapped_column(String(32), nullable=False)
    card_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tarot_cards.id"), nullable=False)
    is_reversed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
