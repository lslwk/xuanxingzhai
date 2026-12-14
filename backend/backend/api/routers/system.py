"""系统公开接口：健康检查、免责声明、引擎规则版本。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.utils import ok
from backend.core.config import settings
from backend.core.database import get_db
from backend.models import AiAgent, EngineRuleVersion, Product, SystemConfig

router = APIRouter(tags=["系统"])


@router.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(SystemConfig).limit(1))
    return ok({"status": "ok", "service": "zhiming-api"})


@router.get("/public/config")
def public_config(db: Session = Depends(get_db)):
    configs = db.scalars(select(SystemConfig).where(SystemConfig.is_public.is_(True))).all()
    return ok({c.config_key: c.config_value for c in configs})


@router.get("/public/guest-limits")
def public_guest_limits():
    return ok({
        "enabled": settings.guest_enabled,
        "profile_limit": settings.guest_profile_limit,
        "login_required_code": settings.auth_required_code,
        "quota_exceeded_code": settings.quota_exceeded_code,
    })


@router.get("/public/engines")
def public_engines(db: Session = Depends(get_db)):
    rows = db.scalars(select(EngineRuleVersion).where(EngineRuleVersion.is_active.is_(True))).all()
    return ok([
        {
            "engine_type": r.engine_type, "rule_version": r.rule_version,
            "engine_version": r.engine_version, "school": r.school,
            "description": r.description,
        }
        for r in rows
    ])


@router.get("/public/home")
def public_home(db: Session = Depends(get_db)):
    agents = db.scalars(select(AiAgent).where(AiAgent.is_active.is_(True)).limit(4)).all()
    products = db.scalars(select(Product).where(Product.status == "active").limit(8)).all()
    return ok({
        "agents": [{"code": a.code, "name": a.name, "summary": a.summary, "avatar_url": a.avatar_url} for a in agents],
        "products": [{"code": p.code, "name": p.name, "category": p.category, "engine_type": p.engine_type} for p in products],
        "engines": ["bazi", "ziwei", "tarot", "astrology"],
    })
