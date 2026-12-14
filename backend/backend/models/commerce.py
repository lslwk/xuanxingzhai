"""情感关系（双人合盘）与商业、运营、系统表。"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base, JSONVariant, TimestampMixin, uuid_pk


# ---------------------------------------------------------------------------
# 情感关系
# ---------------------------------------------------------------------------


class Relationship(Base, TimestampMixin):
    __tablename__ = "relationships"
    __table_args__ = (Index("ix_relationships_creator", "creator_user_id", "created_at"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    creator_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    relation_type: Mapped[str] = mapped_column(String(16), default="love")  # love/marriage/friend/business
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending")  # pending/active/archived
    engine_type: Mapped[str] = mapped_column(String(16), default="bazi")
    analysis: Mapped[dict | None] = mapped_column(JSONVariant, nullable=True)
    report_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("reports.id", ondelete="SET NULL"), nullable=True
    )


class RelationshipParticipant(Base, TimestampMixin):
    """参与者：双方资料需分别授权。"""

    __tablename__ = "relationship_participants"
    __table_args__ = (
        UniqueConstraint("relationship_id", "role", name="uq_relationship_role"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    relationship_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("relationships.id", ondelete="CASCADE"), index=True, nullable=False
    )
    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)  # self/partner
    consent_status: Mapped[str] = mapped_column(String(16), default="pending")  # pending/granted/revoked
    consented_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# ---------------------------------------------------------------------------
# 商业：商品 / 订单 / 支付 / 退款 / 会员 / 权益流水
# ---------------------------------------------------------------------------


class Product(Base, TimestampMixin):
    __tablename__ = "products"

    id: Mapped[uuid.UUID] = uuid_pk()
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)  # report/membership/consult/comic
    engine_type: Mapped[str | None] = mapped_column(String(16), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    entitlement_type: Mapped[str] = mapped_column(String(32), nullable=False)
    entitlement_amount: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(16), default="active")  # active/off_shelf
    sort_order: Mapped[int] = mapped_column(Integer, default=100)


class ProductPrice(Base, TimestampMixin):
    __tablename__ = "product_prices"

    id: Mapped[uuid.UUID] = uuid_pk()
    product_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True, nullable=False
    )
    price_code: Mapped[str] = mapped_column(String(32), nullable=False)  # once/monthly/yearly
    amount_cny: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    original_amount_cny: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    duration_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Order(Base, TimestampMixin):
    __tablename__ = "orders"
    __table_args__ = (
        Index("ix_orders_user_created", "user_id", "created_at"),
        Index("ix_orders_status", "status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    order_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id"), nullable=False)
    price_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("product_prices.id"), nullable=True)
    amount_cny: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    discount_cny: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    payable_cny: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    # created/pending_payment/paid/delivering/completed/cancelled/refunding/refunded
    status: Mapped[str] = mapped_column(String(24), default="created", nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    target_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)  # 报告/关系等业务对象
    coupon_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expire_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Payment(Base, TimestampMixin):
    __tablename__ = "payments"
    __table_args__ = (Index("ix_payments_order", "order_id"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), nullable=False
    )
    provider: Mapped[str] = mapped_column(String(16), nullable=False)  # wechat/alipay/mock
    provider_transaction_id: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    payment_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    amount_cny: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    # created/prepay/pending/succeeded/failed/closed
    status: Mapped[str] = mapped_column(String(16), default="created", nullable=False)
    prepay_payload: Mapped[dict | None] = mapped_column(JSONVariant, nullable=True)
    signature_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    raw_callback: Mapped[dict | None] = mapped_column(JSONVariant, nullable=True)
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Refund(Base, TimestampMixin):
    __tablename__ = "refunds"

    id: Mapped[uuid.UUID] = uuid_pk()
    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), index=True, nullable=False
    )
    payment_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("payments.id"), nullable=True)
    refund_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    amount_cny: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="pending")  # pending/succeeded/failed
    provider_refund_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Membership(Base, TimestampMixin):
    __tablename__ = "memberships"
    __table_args__ = (Index("ix_memberships_user_status", "user_id", "status"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    tier: Mapped[str] = mapped_column(String(16), default="free")  # free/premium/exclusive
    status: Mapped[str] = mapped_column(String(16), default="active")  # active/expired/cancelled
    order_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("orders.id"), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    auto_renew: Mapped[bool] = mapped_column(Boolean, default=False)


class EntitlementTransaction(Base):
    """权益流水：增加、消耗、撤销、退款均可追踪。"""

    __tablename__ = "entitlement_transactions"
    __table_args__ = (
        Index("ix_entitlement_user_created", "user_id", "created_at"),
        Index("ix_entitlement_idempotency", "idempotency_key"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    entitlement_type: Mapped[str] = mapped_column(String(32), nullable=False)
    # grant/consume/revoke/refund/expire
    change_type: Mapped[str] = mapped_column(String(16), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    balance_after: Mapped[int] = mapped_column(Integer, default=0)
    order_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("orders.id"), nullable=True)
    report_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("reports.id"), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True, nullable=False
    )


# ---------------------------------------------------------------------------
# 运营
# ---------------------------------------------------------------------------


class Coupon(Base, TimestampMixin):
    __tablename__ = "coupons"

    id: Mapped[uuid.UUID] = uuid_pk()
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    discount_type: Mapped[str] = mapped_column(String(16), default="amount")  # amount/percent
    discount_value: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    min_amount_cny: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    total_quota: Mapped[int | None] = mapped_column(Integer, nullable=True)
    claimed_count: Mapped[int] = mapped_column(Integer, default=0)
    valid_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="active")


class UserCouponClaim(Base, TimestampMixin):
    __tablename__ = "user_coupon_claims"
    __table_args__ = (UniqueConstraint("user_id", "coupon_id", name="uq_user_coupon"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    coupon_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("coupons.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(16), default="unused")  # unused/used/expired
    used_order_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("orders.id"), nullable=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# ---------------------------------------------------------------------------
# 安全与系统
# ---------------------------------------------------------------------------


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_logs_actor_created", "actor_user_id", "created_at"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    target_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    target_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    detail: Mapped[dict | None] = mapped_column(JSONVariant, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)


class SystemConfig(Base, TimestampMixin):
    __tablename__ = "system_configs"

    id: Mapped[uuid.UUID] = uuid_pk()
    config_key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    config_value: Mapped[dict] = mapped_column(JSONVariant, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)


class EngineRuleVersion(Base, TimestampMixin):
    """计算规则版本：同一输入 + 同一规则版本必须得到相同结果。"""

    __tablename__ = "engine_rule_versions"
    __table_args__ = (
        UniqueConstraint("engine_type", "rule_version", name="uq_engine_rule_version"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    engine_type: Mapped[str] = mapped_column(String(16), nullable=False)
    rule_version: Mapped[str] = mapped_column(String(32), nullable=False)
    engine_version: Mapped[str] = mapped_column(String(64), nullable=False)
    school: Mapped[str | None] = mapped_column(String(32), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    rules: Mapped[dict] = mapped_column(JSONVariant, default=dict)
    source_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
