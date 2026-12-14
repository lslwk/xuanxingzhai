"""双人合盘接口：双方资料需分别授权。"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.schemas import RelationshipCreate
from backend.api.utils import fail, get_owned_profile, ok
from backend.core.database import get_db
from backend.core.security import get_current_user
from backend.engines.astrology import astrology_engine
from backend.engines.bazi import bazi_engine
from backend.models import (
    Profile,
    ProfileAccessGrant,
    Relationship,
    RelationshipParticipant,
)

router = APIRouter(prefix="/relationships", tags=["情感关系"])


@router.post("", status_code=201)
def create_relationship(
    payload: RelationshipCreate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    own = get_owned_profile(db, payload.self_profile_id, user.id)
    partner = db.get(Profile, payload.partner_profile_id)
    if not partner or partner.status == "deleted":
        raise fail("对方档案不存在", 404, 404)

    # 两种情况：对方档案属于当前用户（本人创建），或对方已授权当前用户
    authorized = partner.owner_user_id == user.id
    if not authorized:
        grant = db.scalar(
            select(ProfileAccessGrant).where(
                ProfileAccessGrant.profile_id == partner.id,
                ProfileAccessGrant.grantee_user_id == user.id,
                ProfileAccessGrant.scope == "charts",
                ProfileAccessGrant.status == "active",
            )
        )
        authorized = grant is not None
    if not authorized and not payload.partner_consent_granted:
        raise fail("对方资料未授权，无法进行合盘分析", 403, 403)

    if payload.engine_type == "bazi":
        a = bazi_engine.calculate({
            "birth_date": own.birth_data.birth_date, "birth_time": own.birth_data.birth_time,
            "calendar_type": own.birth_data.calendar_type, "birth_timezone": own.birth_data.birth_timezone,
            "longitude": float(own.birth_data.longitude or 120), "latitude": float(own.birth_data.latitude or 30),
            "time_accuracy": own.birth_data.time_accuracy, "true_solar_time": own.birth_data.true_solar_time,
            "zi_day_rule": own.birth_data.zi_day_rule, "gender": own.gender,
        })
        b = bazi_engine.calculate({
            "birth_date": partner.birth_data.birth_date, "birth_time": partner.birth_data.birth_time,
            "calendar_type": partner.birth_data.calendar_type, "birth_timezone": partner.birth_data.birth_timezone,
            "longitude": float(partner.birth_data.longitude or 120), "latitude": float(partner.birth_data.latitude or 30),
            "time_accuracy": partner.birth_data.time_accuracy, "true_solar_time": partner.birth_data.true_solar_time,
            "zi_day_rule": partner.birth_data.zi_day_rule, "gender": partner.gender,
        })
        analysis = {
            "engine_type": "bazi",
            "party_a": {"day_master": a["pillars"]["day"]["stem"], "pillars": [a["pillars"][k]["gan_zhi"] for k in ("year", "month", "day", "hour")], "five_elements": a["five_elements"]["percentages"]},
            "party_b": {"day_master": b["pillars"]["day"]["stem"], "pillars": [b["pillars"][k]["gan_zhi"] for k in ("year", "month", "day", "hour")], "five_elements": b["five_elements"]["percentages"]},
            "relationship_dimensions": [
                {"name": "日主关系", "value": f"{a['pillars']['day']['stem']} 与 {b['pillars']['day']['stem']}"},
                {"name": "五行分布对比", "value": {k: round(a["five_elements"]["percentages"][k] - b["five_elements"]["percentages"][k], 2) for k in ["木", "火", "土", "金", "水"]}},
            ],
            "rule_version": a["rule_version"],
            "note": "仅呈现双方各自命盘的结构化事实对比，不作婚姻结局判断",
        }
    elif payload.engine_type == "astrology":
        def calc(profile: Profile) -> dict:
            return astrology_engine.calculate({
                "birth_date": profile.birth_data.birth_date, "birth_time": profile.birth_data.birth_time,
                "birth_timezone": profile.birth_data.birth_timezone,
                "longitude": float(profile.birth_data.longitude or 120),
                "latitude": float(profile.birth_data.latitude or 30),
                "time_accuracy": profile.birth_data.time_accuracy,
            })
        a, b = calc(own), calc(partner)
        aspects = [x for x in b["aspects"] if x["body_a"] in (x["body_b"],) ]
        analysis = {
            "engine_type": "astrology",
            "party_a": {"sun": a["sun_sign"], "moon": a["moon_sign"], "ascendant": a["ascendant_sign"]},
            "party_b": {"sun": b["sun_sign"], "moon": b["moon_sign"], "ascendant": b["ascendant_sign"]},
            "relationship_dimensions": [
                {"name": "太阳星座", "value": f"{a['sun_sign']} / {b['sun_sign']}"},
                {"name": "月亮星座", "value": f"{a['moon_sign']} / {b['moon_sign']}"},
            ],
            "rule_version": a["rule_version"],
            "note": "合盘仅对比本命盘事实，不作关系结果预测",
        }
    else:
        raise fail("暂不支持该合盘体系", 400, 400)

    relationship = Relationship(
        creator_user_id=user.id, relation_type=payload.relation_type,
        title=payload.title, engine_type=payload.engine_type,
        status="active", analysis=analysis,
    )
    db.add(relationship)
    db.flush()
    db.add(RelationshipParticipant(
        relationship_id=relationship.id, profile_id=own.id, user_id=user.id,
        role="self", consent_status="granted",
    ))
    db.add(RelationshipParticipant(
        relationship_id=relationship.id, profile_id=partner.id,
        user_id=partner.owner_user_id, role="partner",
        consent_status="granted" if authorized else "pending",
    ))
    db.commit()
    return ok({"id": relationship.id, "title": relationship.title, "analysis": analysis})


@router.get("")
def list_relationships(user=Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Relationship).where(Relationship.creator_user_id == user.id)
        .order_by(Relationship.created_at.desc())
    ).all()
    return ok([
        {"id": str(r.id), "title": r.title, "relation_type": r.relation_type,
         "engine_type": r.engine_type, "status": r.status,
         "created_at": r.created_at.isoformat()}
        for r in rows
    ])


@router.get("/{relationship_id}")
def get_relationship(relationship_id: uuid.UUID, user=Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(Relationship, relationship_id)
    if not row or row.creator_user_id != user.id:
        raise fail("合盘记录不存在", 404, 404)
    return ok({
        "id": str(row.id), "title": row.title, "engine_type": row.engine_type,
        "analysis": row.analysis, "created_at": row.created_at.isoformat(),
    })
