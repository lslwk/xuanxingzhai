"""紫微斗数命盘相关表。"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base, JSONVariant, TimestampMixin, uuid_pk


class ZiweiChart(Base, TimestampMixin):
    __tablename__ = "ziwei_charts"
    __table_args__ = (
        Index("ix_ziwei_charts_profile_created", "profile_id", "created_at"),
        Index("ix_ziwei_charts_profile_school", "profile_id", "school"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    birth_data_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("profile_birth_data.id", ondelete="SET NULL"), nullable=True
    )
    school: Mapped[str] = mapped_column(String(32), default="zhongzhou", nullable=False)
    input_snapshot: Mapped[dict] = mapped_column(JSONVariant, nullable=False)
    lunar_info: Mapped[dict] = mapped_column(JSONVariant, default=dict)
    ming_gong: Mapped[str | None] = mapped_column(String(8), nullable=True)
    shen_gong: Mapped[str | None] = mapped_column(String(8), nullable=True)
    ju_shu: Mapped[str | None] = mapped_column(String(16), nullable=True)
    si_hua: Mapped[dict] = mapped_column(JSONVariant, default=dict)
    da_xian: Mapped[dict] = mapped_column(JSONVariant, default=dict)
    rule_version: Mapped[str] = mapped_column(String(32), nullable=False)
    engine_version: Mapped[str] = mapped_column(String(64), nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class ZiweiPalace(Base):
    """十二宫。"""

    __tablename__ = "ziwei_palaces"
    __table_args__ = (
        UniqueConstraint("chart_id", "branch", name="uq_ziwei_palace_branch"),
        Index("ix_ziwei_palaces_chart", "chart_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    chart_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("ziwei_charts.id", ondelete="CASCADE"), nullable=False
    )
    branch: Mapped[str] = mapped_column(String(4), nullable=False)  # 子丑寅卯...
    palace_name: Mapped[str] = mapped_column(String(16), nullable=False)  # 命宫/兄弟/夫妻...
    stem: Mapped[str | None] = mapped_column(String(4), nullable=True)
    is_ming: Mapped[bool] = mapped_column(Boolean, default=False)
    is_shen: Mapped[bool] = mapped_column(Boolean, default=False)
    da_xian_range: Mapped[str | None] = mapped_column(String(32), nullable=True)
    detail: Mapped[dict] = mapped_column(JSONVariant, default=dict)


class ZiweiStar(Base):
    """星曜分布。"""

    __tablename__ = "ziwei_stars"
    __table_args__ = (
        Index("ix_ziwei_stars_chart_palace", "chart_id", "palace_branch"),
        UniqueConstraint("chart_id", "palace_branch", "star_name", name="uq_ziwei_star"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    chart_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("ziwei_charts.id", ondelete="CASCADE"), nullable=False
    )
    palace_branch: Mapped[str] = mapped_column(String(4), nullable=False)
    star_name: Mapped[str] = mapped_column(String(16), nullable=False)
    star_type: Mapped[str] = mapped_column(String(16), default="major")  # major/minor/adjective
    brightness: Mapped[str | None] = mapped_column(String(8), nullable=True)  # 庙旺得利不陷
    si_hua: Mapped[str | None] = mapped_column(String(8), nullable=True)  # 化禄/化权/化科/化忌
    detail: Mapped[dict] = mapped_column(JSONVariant, default=dict)
