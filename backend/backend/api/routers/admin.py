"""运营后台只读接口（写入接口按模块逐步开放）。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.api.utils import ok
from backend.core.database import get_db
from backend.core.security import require_admin
from backend.models import (
    AiAgent,
    AiUsageRecord,
    AuditLog,
    EngineRuleVersion,
    Order,
    Payment,
    Product,
    Report,
    User,
)

router = APIRouter(prefix="/admin", tags=["管理后台"])


@router.get("/overview")
def overview(
    db: Session = Depends(get_db), _admin=Depends(require_admin),
):
    def count(model) -> int:
        return db.scalar(select(func.count()).select_from(model)) or 0

    revenue = db.scalar(select(func.coalesce(func.sum(Order.payable_cny), 0.0)).where(Order.status.in_(["paid", "completed"]))) or 0
    ai_cost = db.scalar(select(func.coalesce(func.sum(AiUsageRecord.cost_cny), 0.0))) or 0
    return ok({
        "users": db.scalar(select(func.count()).select_from(User).where(User.status == "active")) or 0,
        "guest_sessions": db.scalar(select(func.count()).select_from(User).where(User.status == "guest")) or 0,
        "orders": count(Order), "reports": count(Report),
        "agents": count(AiAgent), "products": count(Product),
        "revenue_cny": round(float(revenue), 2), "ai_cost_cny": round(float(ai_cost), 2),
        "paid_orders": db.scalar(select(func.count()).select_from(Order).where(Order.status.in_(["paid", "completed"]))) or 0,
    })


@router.get("/users")
def users(limit: int = 100, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    rows = db.scalars(select(User).order_by(User.created_at.desc()).limit(min(limit, 500))).all()
    return ok([
        {"id": str(u.id), "email": u.email, "nickname": u.nickname,
         "status": u.status, "is_guest": u.is_guest, "is_admin": u.is_admin,
         "created_at": u.created_at.isoformat()}
        for u in rows
    ])


@router.get("/orders")
def orders(limit: int = 100, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    rows = db.scalars(select(Order).order_by(Order.created_at.desc()).limit(min(limit, 500))).all()
    return ok([
        {"id": str(o.id), "order_no": o.order_no, "user_id": str(o.user_id),
         "subject": o.subject, "payable_cny": float(o.payable_cny),
         "status": o.status, "created_at": o.created_at.isoformat()}
        for o in rows
    ])


@router.get("/engine-rules")
def engine_rules(db: Session = Depends(get_db), _admin=Depends(require_admin)):
    rows = db.scalars(select(EngineRuleVersion).order_by(EngineRuleVersion.engine_type)).all()
    return ok([
        {"id": str(r.id), "engine_type": r.engine_type, "rule_version": r.rule_version,
         "engine_version": r.engine_version, "school": r.school,
         "description": r.description, "rules": r.rules, "is_active": r.is_active}
        for r in rows
    ])


@router.get("/audit-logs")
def audit_logs(limit: int = 100, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    rows = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(min(limit, 500))).all()
    return ok([
        {"id": str(r.id), "action": r.action, "actor_user_id": str(r.actor_user_id) if r.actor_user_id else None,
         "target_type": r.target_type, "target_id": r.target_id, "created_at": r.created_at.isoformat()}
        for r in rows
    ])


@router.get("/agents")
def agents(db: Session = Depends(get_db), _admin=Depends(require_admin)):
    rows = db.scalars(select(AiAgent)).all()
    return ok([
        {"id": str(a.id), "code": a.code, "name": a.name,
         "membership_tier": a.membership_tier, "is_active": a.is_active,
         "allowed_engines": a.allowed_engines}
        for a in rows
    ])


@router.get("/products")
def products(db: Session = Depends(get_db), _admin=Depends(require_admin)):
    rows = db.scalars(select(Product)).all()
    return ok([
        {"id": str(p.id), "code": p.code, "name": p.name, "category": p.category,
         "status": p.status, "entitlement_type": p.entitlement_type}
        for p in rows
    ])


@router.get("/ai-usage")
def ai_usage(db: Session = Depends(get_db), _admin=Depends(require_admin)):
    rows = db.scalars(select(AiUsageRecord).order_by(AiUsageRecord.created_at.desc()).limit(200)).all()
    return ok([
        {"id": str(r.id), "provider": r.provider, "model_name": r.model_name,
         "prompt_tokens": r.prompt_tokens, "completion_tokens": r.completion_tokens,
         "cost_cny": r.cost_cny, "status": r.status, "created_at": r.created_at.isoformat()}
        for r in rows
    ])
