"""八字命盘相关表。

结构化数据（四柱、大运）独立存储，JSONB 仅用于输入快照与扩展结构，
避免后续分析与筛选完全依赖 JSONB（PRD 5.4）。
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base, JSONVariant, TimestampMixin, uuid_pk


class BaziChart(Base, TimestampMixin):
    __tablename__ = "bazi_charts"
    __table_args__ = (
        Index("ix_bazi_charts_profile_created", "profile_id", "created_at"),
        Index("ix_bazi_charts_profile_version", "profile_id", "rule_version"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    birth_data_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("profile_birth_data.id", ondelete="SET NULL"), nullable=True
    )
    input_snapshot: Mapped[dict] = mapped_column(JSONVariant, nullable=False)
    lunar_info: Mapped[dict] = mapped_column(JSONVariant, default=dict)
    pillars: Mapped[dict] = mapped_column(JSONVariant, nullable=False)
    five_elements: Mapped[dict] = mapped_column(JSONVariant, nullable=False)
    ten_gods: Mapped[dict] = mapped_column(JSONVariant, nullable=False)
    shen_sha: Mapped[dict] = mapped_column(JSONVariant, default=dict)
    strength: Mapped[dict] = mapped_column(JSONVariant, default=dict)
    analysis: Mapped[dict] = mapped_column(JSONVariant, default=dict)
    luck_cycles: Mapped[dict] = mapped_column(JSONVariant, default=dict)
    rule_version: Mapped[str] = mapped_column(String(32), nullable=False)
    engine_version: Mapped[str] = mapped_column(String(32), nullable=False)
    is_current: Mapped[bool] = mapped_column(default=True, nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class BaziPillar(Base):
    """四柱明细：年/月/日/时。"""

    __tablename__ = "bazi_pillars"
    __table_args__ = (
        UniqueConstraint("chart_id", "pillar_type", name="uq_bazi_pillar_type"),
        Index("ix_bazi_pillars_chart", "chart_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    chart_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("bazi_charts.id", ondelete="CASCADE"), nullable=False
    )
    pillar_type: Mapped[str] = mapped_column(String(8), nullable=False)  # year/month/day/hour
    heavenly_stem: Mapped[str] = mapped_column(String(4), nullable=False)
    earthly_branch: Mapped[str] = mapped_column(String(4), nullable=False)
    hidden_stems: Mapped[dict] = mapped_column(JSONVariant, default=dict)
    ten_god_stem: Mapped[str | None] = mapped_column(String(16), nullable=True)
    ten_gods_branch: Mapped[dict] = mapped_column(JSONVariant, default=dict)
    na_yin: Mapped[str | None] = mapped_column(String(32), nullable=True)
    twelve_stage: Mapped[str | None] = mapped_column(String(16), nullable=True)
    xun_kong: Mapped[str | None] = mapped_column(String(16), nullable=True)


class BaziLuckCycle(Base):
    """大运 / 流年 / 流月。"""

    __tablename__ = "bazi_luck_cycles"
    __table_args__ = (
        Index("ix_bazi_luck_chart_type", "chart_id", "cycle_type"),
        UniqueConstraint("chart_id", "cycle_type", "sequence", name="uq_bazi_luck_seq"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    chart_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("bazi_charts.id", ondelete="CASCADE"), nullable=False
    )
    cycle_type: Mapped[str] = mapped_column(String(16), nullable=False)  # dayun/liunian/liuyue
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    gan_zhi: Mapped[str] = mapped_column(String(8), nullable=False)
    start_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    start_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    end_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    age_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ten_god: Mapped[str | None] = mapped_column(String(16), nullable=True)
    detail: Mapped[dict] = mapped_column(JSONVariant, default=dict)
