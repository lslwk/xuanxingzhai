"""西方占星本命盘相关表（与八字系统分离计算，共用出生资料）。"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base, JSONVariant, TimestampMixin, uuid_pk


class NatalChart(Base, TimestampMixin):
    __tablename__ = "natal_charts"
    __table_args__ = (Index("ix_natal_charts_profile_created", "profile_id", "created_at"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    birth_data_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("profile_birth_data.id", ondelete="SET NULL"), nullable=True
    )
    input_snapshot: Mapped[dict] = mapped_column(JSONVariant, nullable=False)
    house_system: Mapped[str] = mapped_column(String(16), default="placidus")
    sun_sign: Mapped[str | None] = mapped_column(String(16), nullable=True)
    moon_sign: Mapped[str | None] = mapped_column(String(16), nullable=True)
    ascendant_sign: Mapped[str | None] = mapped_column(String(16), nullable=True)
    midheaven_sign: Mapped[str | None] = mapped_column(String(16), nullable=True)
    rule_version: Mapped[str] = mapped_column(String(32), nullable=False)
    engine_version: Mapped[str] = mapped_column(String(64), nullable=False)
    is_current: Mapped[bool] = mapped_column(default=True, nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class NatalPlanet(Base):
    __tablename__ = "natal_planets"
    __table_args__ = (
        UniqueConstraint("chart_id", "body", name="uq_natal_planet_body"),
        Index("ix_natal_planets_chart", "chart_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    chart_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("natal_charts.id", ondelete="CASCADE"), nullable=False
    )
    body: Mapped[str] = mapped_column(String(16), nullable=False)  # Sun/Moon/Mercury...
    longitude: Mapped[float] = mapped_column(Numeric(10, 6), nullable=False)
    latitude: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    speed: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    sign: Mapped[str] = mapped_column(String(16), nullable=False)
    sign_degree: Mapped[float] = mapped_column(Numeric(8, 4), nullable=False)
    house: Mapped[int | None] = mapped_column(nullable=True)
    is_retrograde: Mapped[bool] = mapped_column(default=False, nullable=False)
    detail: Mapped[dict] = mapped_column(JSONVariant, default=dict)


class NatalHouse(Base):
    __tablename__ = "natal_houses"
    __table_args__ = (
        UniqueConstraint("chart_id", "house_number", name="uq_natal_house_number"),
        Index("ix_natal_houses_chart", "chart_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    chart_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("natal_charts.id", ondelete="CASCADE"), nullable=False
    )
    house_number: Mapped[int] = mapped_column(nullable=False)
    cusp_longitude: Mapped[float] = mapped_column(Numeric(10, 6), nullable=False)
    sign: Mapped[str] = mapped_column(String(16), nullable=False)
    sign_degree: Mapped[float] = mapped_column(Numeric(8, 4), nullable=False)


class NatalAspect(Base):
    __tablename__ = "natal_aspects"
    __table_args__ = (Index("ix_natal_aspects_chart", "chart_id"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    chart_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("natal_charts.id", ondelete="CASCADE"), nullable=False
    )
    body_a: Mapped[str] = mapped_column(String(16), nullable=False)
    body_b: Mapped[str] = mapped_column(String(16), nullable=False)
    aspect_type: Mapped[str] = mapped_column(String(16), nullable=False)  # conjunction/trine/square...
    angle: Mapped[float] = mapped_column(Numeric(6, 2), nullable=False)
    orb: Mapped[float] = mapped_column(Numeric(6, 3), nullable=False)
    strength: Mapped[float] = mapped_column(Numeric(5, 3), default=1.0)
    is_applying: Mapped[bool | None] = mapped_column(nullable=True)
