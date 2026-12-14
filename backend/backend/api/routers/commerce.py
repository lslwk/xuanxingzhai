"""商品、订单、支付与会员接口。

支付状态机完全在服务端：前端成功页不发放权益。
生产接入微信/支付宝时必须验签 + 主动查单 + 幂等，当前 mock 仅用于联调。
"""

from __future__ import annotations

import hashlib
import hmac
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.schemas import OrderCreate, PaymentCreate
from backend.api.utils import fail, ok
from backend.core.config import settings
from backend.core.database import get_db
from backend.core.security import require_admin, require_registered
from backend.models import (
    EntitlementTransaction,
    Membership,
    Order,
    Payment,
    Product,
    ProductPrice,
    Refund,
)

router = APIRouter(prefix="/commerce", tags=["商业"])


def as_utc(value):
    """SQLite 读回的时间可能是 naive datetime，统一按 UTC 处理。"""
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def order_no() -> str:
    now = datetime.now(timezone.utc)
    return f"ZM{now.strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:8].upper()}"


def payment_no() -> str:
    return f"PAY{uuid.uuid4().hex[:16].upper()}"


@router.get("/products")
def list_products(db: Session = Depends(get_db)):
    products = db.scalars(select(Product).where(Product.status == "active").order_by(Product.sort_order)).all()
    result = []
    for p in products:
        prices = db.scalars(
            select(ProductPrice).where(ProductPrice.product_id == p.id, ProductPrice.is_active.is_(True))
        ).all()
        result.append({
            "id": str(p.id), "code": p.code, "name": p.name, "category": p.category,
            "description": p.description, "engine_type": p.engine_type,
            "entitlement_type": p.entitlement_type,
            "prices": [
                {"id": str(pr.id), "code": pr.price_code, "amount_cny": float(pr.amount_cny),
                 "duration_days": pr.duration_days}
                for pr in prices
            ],
        })
    return ok(result)


@router.post("/orders", status_code=201)
def create_order(
    payload: OrderCreate,
    user=Depends(require_registered),
    db: Session = Depends(get_db),
):
    if payload.idempotency_key:
        existing = db.scalar(
            select(Order).where(Order.idempotency_key == payload.idempotency_key, Order.user_id == user.id)
        )
        if existing:
            return ok({"id": existing.id, "order_no": existing.order_no, "status": existing.status})

    product = db.scalar(select(Product).where(Product.code == payload.product_code, Product.status == "active"))
    if not product:
        raise fail("商品不存在或已下架", 404, 404)
    price = db.scalar(
        select(ProductPrice).where(
            ProductPrice.product_id == product.id,
            ProductPrice.price_code == payload.price_code,
            ProductPrice.is_active.is_(True),
        )
    )
    if not price:
        raise fail("价格方案不存在", 404, 404)

    amount = float(price.amount_cny)
    order = Order(
        order_no=order_no(), user_id=user.id, product_id=product.id, price_id=price.id,
        amount_cny=amount, discount_cny=0, payable_cny=amount,
        status="created", subject=product.name, target_id=payload.target_id,
        idempotency_key=payload.idempotency_key,
        expire_at=datetime.now(timezone.utc) + timedelta(minutes=30),
    )
    db.add(order)
    db.commit()
    return ok({"id": order.id, "order_no": order.order_no, "status": order.status,
               "payable_cny": amount, "product_name": product.name})


@router.get("/orders")
def list_orders(user=Depends(require_registered), db: Session = Depends(get_db)):
    orders = db.scalars(
        select(Order).where(Order.user_id == user.id).order_by(Order.created_at.desc()).limit(100)
    ).all()
    return ok([
        {
            "id": str(o.id), "order_no": o.order_no, "subject": o.subject,
            "amount_cny": float(o.payable_cny), "status": o.status,
            "created_at": o.created_at.isoformat(),
        }
        for o in orders
    ])


@router.post("/payments")
def create_payment(
    payload: PaymentCreate,
    user=Depends(require_registered),
    db: Session = Depends(get_db),
):
    order = db.get(Order, payload.order_id)
    if not order or order.user_id != user.id:
        raise fail("订单不存在", 404, 404)
    if order.status not in ("created", "pending_payment"):
        raise fail("订单状态不允许支付", 409, 409)
    if order.expire_at and as_utc(order.expire_at) < datetime.now(timezone.utc):
        order.status = "cancelled"
        db.commit()
        raise fail("订单已超时关闭", 409, 409)

    provider = payload.provider if settings.payment_provider == "mock" else settings.payment_provider
    payment = Payment(
        order_id=order.id, provider=provider, payment_no=payment_no(),
        amount_cny=order.payable_cny, status="pending",
        prepay_payload={
            "mode": "mock",
            "checkout_url": f"/mock-pay/{order.order_no}",
            "expires_at": order.expire_at.isoformat() if order.expire_at else None,
        },
    )
    db.add(payment)
    order.status = "pending_payment"
    db.commit()
    return ok({
        "payment_id": payment.id, "payment_no": payment.payment_no,
        "provider": provider, "prepay": payment.prepay_payload,
        "callback_url": "/api/v1/commerce/payments/mock/callback",
    })


def sign_callback(payment_no: str, status: str) -> str:
    raw = f"{payment_no}|{status}".encode("utf-8")
    return hmac.new(settings.jwt_secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()


@router.post("/payments/mock/callback")
async def mock_callback(request: Request, db: Session = Depends(get_db)):
    """开发联调用的支付回调。生产必须替换为真实渠道验签 + 主动查单。"""
    body = await request.json()
    payment_no_value = body.get("payment_no")
    status_value = body.get("status")
    signature = body.get("signature")
    if not payment_no_value or status_value not in ("succeeded", "failed"):
        raise fail("回调参数错误", 400, 400)
    if settings.is_production:
        expected = sign_callback(payment_no_value, status_value)
        if not hmac.compare_digest(expected, str(signature or "")):
            raise fail("回调验签失败", 401, 401)

    payment = db.scalar(select(Payment).where(Payment.payment_no == payment_no_value))
    if not payment:
        raise fail("支付单不存在", 404, 404)
    if payment.status == "succeeded":
        return ok({"idempotent": True})

    payment.raw_callback = body
    payment.notified_at = datetime.now(timezone.utc)
    order = db.get(Order, payment.order_id)
    if not order:
        raise fail("关联订单不存在", 404, 404)
    if status_value == "failed":
        payment.status = "failed"
        order.status = "created"
        db.commit()
        return ok({"status": "failed"})

    if float(payment.amount_cny) != float(order.payable_cny):
        raise fail("回调金额与订单金额不一致", 409, 409)

    payment.status = "succeeded"
    payment.provider_transaction_id = body.get("transaction_id") or payment.payment_no
    payment.signature_verified = bool(settings.is_production)
    order.status = "paid"
    order.paid_at = datetime.now(timezone.utc)

    # 幂等发放权益：以支付单号为幂等键
    idem = f"payment:{payment.payment_no}"
    existing = db.scalar(
        select(EntitlementTransaction).where(EntitlementTransaction.idempotency_key == idem)
    )
    if not existing:
        product = db.get(Product, order.product_id)
        db.add(EntitlementTransaction(
            user_id=order.user_id, entitlement_type=product.entitlement_type,
            change_type="grant", amount=product.entitlement_amount,
            balance_after=product.entitlement_amount, order_id=order.id,
            idempotency_key=idem,
            note=f"{product.name} 支付成功后发放",
        ))
        if product.category == "membership":
            price = db.get(ProductPrice, order.price_id)
            started = order.paid_at
            expires = started + timedelta(days=price.duration_days or 30)
            membership = Membership(
                user_id=order.user_id, tier="premium" if "premium" in product.code else "exclusive",
                status="active", order_id=order.id, started_at=started, expires_at=expires,
            )
            db.add(membership)
    db.commit()
    return ok({"status": "succeeded", "order_status": order.status})


@router.get("/membership")
def get_membership(user=Depends(require_registered), db: Session = Depends(get_db)):
    memberships = db.scalars(
        select(Membership).where(Membership.user_id == user.id).order_by(Membership.created_at.desc())
    ).all()
    active = next((m for m in memberships if m.status == "active" and
                   (m.expires_at is None or as_utc(m.expires_at) > datetime.now(timezone.utc))), None)
    transactions = db.scalars(
        select(EntitlementTransaction).where(EntitlementTransaction.user_id == user.id)
        .order_by(EntitlementTransaction.created_at.desc()).limit(50)
    ).all()
    return ok({
        "tier": active.tier if active else "free",
        "expires_at": active.expires_at.isoformat() if active and active.expires_at else None,
        "entitlements": [
            {"type": t.entitlement_type, "change_type": t.change_type, "amount": t.amount,
             "created_at": t.created_at.isoformat()}
            for t in transactions
        ],
    })


@router.post("/refunds", status_code=202)
def create_refund(order_id: uuid.UUID, reason: str | None = None,
                  user=Depends(require_registered), db: Session = Depends(get_db)):
    order = db.get(Order, order_id)
    if not order or order.user_id != user.id:
        raise fail("订单不存在", 404, 404)
    if order.status != "paid":
        raise fail("仅已支付订单可申请退款", 409, 409)
    payment = db.scalar(select(Payment).where(Payment.order_id == order.id, Payment.status == "succeeded"))
    refund = Refund(
        order_id=order.id, payment_id=payment.id if payment else None,
        refund_no=f"RF{uuid.uuid4().hex[:14].upper()}",
        amount_cny=order.payable_cny, reason=reason, status="pending",
    )
    db.add(refund)
    order.status = "refunding"
    db.commit()
    return ok({"refund_id": refund.id, "status": refund.status, "note": "退款需人工/渠道处理"})
