"""四大命理体系计算接口。

计算由专业引擎执行，AI 不参与排盘；结果与规则版本一并落库。
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.schemas import CalculateRequest, ProfileOut, TarotDrawRequest
from backend.api.utils import birth_data_to_engine, fail, get_owned_profile, ok
from backend.core.config import settings
from backend.core.database import get_db
from backend.core.security import get_current_user
from backend.ai.topics import build_topics
from backend.engines.astrology import astrology_engine
from backend.engines.astrology.engine import ASPECTS, BODIES, compute_distributions
from backend.engines.base import EngineUnavailableError
from backend.engines.bazi import bazi_engine
from backend.engines.tarot import tarot_engine
from backend.engines.ziwei import ziwei_engine
from backend.engines.ziwei.engine import san_fang_si_zheng
from backend.models import (
    NatalChart,
    BaziChart,
    BaziLuckCycle,
    BaziPillar,
    DivinationCardDraw,
    DivinationRecord,
    NatalAspect,
    NatalHouse,
    NatalPlanet,
    TarotCard,
    TarotDeck,
    TarotSpread,
    ZiweiChart,
    ZiweiPalace,
    ZiweiStar,
)

router = APIRouter(prefix="/calc", tags=["命理计算"])


def _snapshot(engine_name: str) -> dict:
    return {"engine": engine_name, "generated_at": datetime.now(timezone.utc).isoformat()}


@router.post("/bazi")
def calculate_bazi(payload: CalculateRequest, user=Depends(get_current_user), db: Session = Depends(get_db)):
    profile = get_owned_profile(db, payload.profile_id, user.id)
    engine_input = birth_data_to_engine(profile)
    rule_version = payload.rule_version or settings.bazi_rule_version
    try:
        result = bazi_engine.calculate(engine_input, rule_version)
    except EngineUnavailableError as exc:
        raise fail(str(exc), 503, 503) from None
    issues = bazi_engine.validate(result)

    chart = BaziChart(
        profile_id=profile.id,
        birth_data_id=profile.birth_data.id if profile.birth_data else None,
        input_snapshot=result["input"],
        lunar_info=result["lunar"],
        pillars=result["pillars"],
        five_elements=result["five_elements"],
        ten_gods=result["ten_gods"],
        shen_sha=result["shen_sha"],
        strength=result["strength"],
        analysis={
            "pattern": result["pattern"],
            "yong_shen": result["yong_shen"],
            "san_yuan": result["san_yuan"],
        },
        luck_cycles=result["luck_cycles"],
        rule_version=result["rule_version"],
        engine_version=result["engine_version"],
        calculated_at=datetime.now(timezone.utc),
    )
    db.add(chart)
    db.flush()
    for key in ("year", "month", "day", "hour"):
        p = result["pillars"][key]
        db.add(BaziPillar(
            chart_id=chart.id, pillar_type=key,
            heavenly_stem=p["stem"], earthly_branch=p["branch"],
            hidden_stems=p["hidden_stems"], ten_god_stem=p["ten_god_stem"],
            ten_gods_branch=p["ten_gods_branch"], na_yin=p["na_yin"],
            twelve_stage=p["twelve_stage"], xun_kong=p["xun_kong"],
        ))
    for item in result["luck_cycles"]["da_yun"][:80]:
        db.add(BaziLuckCycle(
            chart_id=chart.id, cycle_type="dayun", sequence=item["sequence"],
            gan_zhi=item["gan_zhi"], start_year=item["start_year"],
            end_year=item["end_year"], age_start=item.get("start_age"),
            ten_god=item.get("ten_god"), detail=item,
        ))
    db.commit()
    return ok({
        "chart_id": chart.id, "engine_type": "bazi",
        "rule_version": result["rule_version"], "engine_version": result["engine_version"],
        "result": result, "validation_issues": issues,
    })


@router.post("/ziwei")
def calculate_ziwei(payload: CalculateRequest, user=Depends(get_current_user), db: Session = Depends(get_db)):
    profile = get_owned_profile(db, payload.profile_id, user.id)
    engine_input = birth_data_to_engine(profile)
    engine_input["school"] = payload.school
    engine_input["zi_day_rule"] = profile.birth_data.zi_day_rule if profile.birth_data else "zi_chu"
    engine_input["horoscope_date"] = payload.horoscope_date
    try:
        result = ziwei_engine.calculate(engine_input)
    except EngineUnavailableError as exc:
        raise fail(str(exc), 503, 503) from None
    issues = ziwei_engine.validate(result)

    chart = ZiweiChart(
        profile_id=profile.id,
        birth_data_id=profile.birth_data.id if profile.birth_data else None,
        school=payload.school,
        input_snapshot=result["input"],
        lunar_info={
            "lunar_date": result["lunar_date"], "chinese_date": result["chinese_date"],
            "time": result["time"], "time_range": result["time_range"],
            "sign": result["sign"], "zodiac": result["zodiac"],
            "soul": result["soul"], "body": result["body"],
        },
        ming_gong=result["ming_gong"], shen_gong=result["shen_gong"],
        ju_shu=result["ju_shu"], si_hua=result["si_hua"], da_xian=result["da_xian"],
        rule_version=result["rule_version"], engine_version=result["engine_version"],
        calculated_at=datetime.now(timezone.utc),
    )
    db.add(chart)
    db.flush()
    for p in result["palaces"]:
        db.add(ZiweiPalace(
            chart_id=chart.id, branch=p["earthlyBranch"], palace_name=p["name"],
            stem=p["heavenlyStem"], is_ming=(p["name"] == "命宫"), is_shen=p["isBodyPalace"],
            da_xian_range=str(p["decadal"]["range"]) if p.get("decadal") else None,
            detail=p,
        ))
        for group, star_type in (("majorStars", "major"), ("minorStars", "minor"), ("adjectiveStars", "adjective")):
            for star in p.get(group, []):
                db.add(ZiweiStar(
                    chart_id=chart.id, palace_branch=p["earthlyBranch"],
                    star_name=star["name"], star_type=star_type,
                    brightness=star.get("brightness"), si_hua=star.get("mutagen"), detail=star,
                ))
    db.commit()
    return ok({
        "chart_id": chart.id, "engine_type": "ziwei",
        "rule_version": result["rule_version"], "engine_version": result["engine_version"],
        "result": result, "validation_issues": issues,
    })


@router.post("/astrology")
def calculate_astrology(payload: CalculateRequest, user=Depends(get_current_user), db: Session = Depends(get_db)):
    profile = get_owned_profile(db, payload.profile_id, user.id)
    engine_input = birth_data_to_engine(profile)
    engine_input["house_system"] = payload.house_system
    try:
        result = astrology_engine.calculate(engine_input)
    except EngineUnavailableError as exc:
        raise fail(str(exc), 503, 503) from None
    issues = astrology_engine.validate(result)

    chart = NatalChart(
        profile_id=profile.id,
        birth_data_id=profile.birth_data.id if profile.birth_data else None,
        input_snapshot=result["input"],
        house_system=result["house_system"],
        sun_sign=result["sun_sign"], moon_sign=result["moon_sign"],
        ascendant_sign=result["ascendant_sign"], midheaven_sign=result["midheaven_sign"],
        rule_version=result["rule_version"], engine_version=result["engine_version"],
        calculated_at=datetime.now(timezone.utc),
    )
    db.add(chart)
    db.flush()
    for p in result["planets"]:
        db.add(NatalPlanet(
            chart_id=chart.id, body=p["body"], longitude=p["longitude"],
            sign=p["sign"], sign_degree=p["sign_degree"], house=p["house"],
            is_retrograde=p["is_retrograde"], detail=p,
        ))
    for h in result["houses"]:
        db.add(NatalHouse(
            chart_id=chart.id, house_number=h["house_number"],
            cusp_longitude=h["cusp_longitude"], sign=h["sign"], sign_degree=h["sign_degree"],
        ))
    for a in result["aspects"]:
        db.add(NatalAspect(
            chart_id=chart.id, body_a=a["body_a"], body_b=a["body_b"],
            aspect_type=a["aspect_type"], angle=a["angle"], orb=a["orb"],
            strength=a["strength"],
        ))
    db.commit()
    return ok({
        "chart_id": chart.id, "engine_type": "astrology",
        "rule_version": result["rule_version"], "engine_version": result["engine_version"],
        "result": result, "validation_issues": issues,
    })


@router.post("/tarot")
def draw_tarot(payload: TarotDrawRequest, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.profile_id:
        get_owned_profile(db, payload.profile_id, user.id)
    result = tarot_engine.calculate(payload.model_dump())
    issues = tarot_engine.validate(result)

    deck = db.scalar(select(TarotDeck).where(TarotDeck.code == "rider_waite_cn"))
    spread = db.scalar(select(TarotSpread).where(TarotSpread.code == payload.spread_code))
    if not deck or not spread:
        raise fail("牌库或牌阵未初始化，请先执行种子脚本", 500, 500)

    record = DivinationRecord(
        user_id=user.id, profile_id=payload.profile_id, deck_id=deck.id, spread_id=spread.id,
        topic=payload.topic, question=payload.question,
        rng_algorithm=result["input"]["rng_algorithm"],
        rule_version=result["rule_version"], engine_version=result["engine_version"],
    )
    db.add(record)
    db.flush()
    card_id_by_index = {
        c.card_index: c.id for c in db.scalars(select(TarotCard).where(TarotCard.deck_id == deck.id)).all()
    }
    for draw in result["draws"]:
        db.add(DivinationCardDraw(
            record_id=record.id, position_index=draw["position_index"],
            position_name=draw["position_name"], card_id=card_id_by_index[draw["card_index"]],
            is_reversed=draw["is_reversed"],
        ))
    db.commit()
    return ok({
        "record_id": record.id, "engine_type": "tarot",
        "rule_version": result["rule_version"], "engine_version": result["engine_version"],
        "result": result, "validation_issues": issues,
    })


@router.get("/tarot/history")
def tarot_history(user=Depends(get_current_user), db: Session = Depends(get_db)):
    records = db.scalars(
        select(DivinationRecord).where(DivinationRecord.user_id == user.id)
        .order_by(DivinationRecord.created_at.desc()).limit(50)
    ).all()
    result = []
    for r in records:
        spread = db.get(TarotSpread, r.spread_id)
        result.append({
            "id": str(r.id), "question": r.question, "topic": r.topic,
            "profile_id": str(r.profile_id) if r.profile_id else None,
            "created_at": r.created_at.isoformat(),
            "spread_code": spread.code if spread else None,
            "spread_name": spread.name_cn if spread else None,
            "card_count": spread.card_count if spread else None,
        })
    return ok(result)


@router.get("/tarot/history/{record_id}")
def tarot_record(record_id: uuid.UUID, user=Depends(get_current_user), db: Session = Depends(get_db)):
    record = db.get(DivinationRecord, record_id)
    if not record or record.user_id != user.id:
        raise fail("抽牌记录不存在", 404, 404)
    spread = db.get(TarotSpread, record.spread_id)
    positions = {p["index"]: p for p in (spread.positions if spread else [])}
    draws = db.scalars(
        select(DivinationCardDraw).where(DivinationCardDraw.record_id == record.id)
        .order_by(DivinationCardDraw.position_index)
    ).all()
    cards = []
    for d in draws:
        card = db.get(TarotCard, d.card_id)
        if not card:
            continue
        cards.append({
            "position_index": d.position_index,
            "position": d.position_name,
            "position_meaning": positions.get(d.position_index, {}).get("meaning"),
            "card_name": card.name_cn, "card_name_en": card.name_en,
            "arcana": card.arcana, "suit": card.suit,
            "is_reversed": d.is_reversed,
            "orientation": "逆位" if d.is_reversed else "正位",
            "keywords": card.reversed_keywords if d.is_reversed else card.upright_keywords,
            "meaning": card.reversed_meaning if d.is_reversed else card.upright_meaning,
        })
    return ok({
        "id": str(record.id), "question": record.question, "topic": record.topic,
        "profile_id": str(record.profile_id) if record.profile_id else None,
        "created_at": record.created_at.isoformat(),
        "rule_version": record.rule_version, "engine_version": record.engine_version,
        "rng_algorithm": record.rng_algorithm,
        "spread": {"code": spread.code, "name_cn": spread.name_cn} if spread else None,
        "draws": cards,
    })


ASPECT_NAMES = {code: name for code, name, _angle, _orb in ASPECTS}
BODY_NAMES = {code: name_cn for code, _body, name_cn in BODIES}
BODY_NAMES.update({"Ascendant": "上升", "Midheaven": "中天"})


def reconstruct_result(db: Session, engine: str, chart) -> dict:
    """从结构化表重建与排盘接口一致的 result 结构。"""
    if engine == "bazi":
        return {
            "engine_type": "bazi",
            "input": chart.input_snapshot,
            "lunar": chart.lunar_info or {},
            "pillars": chart.pillars,
            "five_elements": chart.five_elements,
            "ten_gods": chart.ten_gods,
            "shen_sha": chart.shen_sha,
            "strength": chart.strength or {},
            **(chart.analysis or {}),
            "luck_cycles": chart.luck_cycles,
        }
    if engine == "ziwei":
        palaces = db.scalars(
            select(ZiweiPalace).where(ZiweiPalace.chart_id == chart.id).order_by(ZiweiPalace.id)
        ).all()
        palace_details = [p.detail for p in palaces]
        return {
            "engine_type": "ziwei",
            "input": chart.input_snapshot,
            "school": chart.school,
            "ju_shu": chart.ju_shu,
            "ming_gong": chart.ming_gong,
            "shen_gong": chart.shen_gong,
            "si_hua": chart.si_hua,
            "da_xian": chart.da_xian,
            "palaces": palace_details,
            "san_fang_si_zheng": san_fang_si_zheng(palace_details),
            **(chart.lunar_info or {}),
        }
    if engine == "astrology":
        planets = db.scalars(select(NatalPlanet).where(NatalPlanet.chart_id == chart.id)).all()
        houses = db.scalars(
            select(NatalHouse).where(NatalHouse.chart_id == chart.id).order_by(NatalHouse.house_number)
        ).all()
        aspects = db.scalars(select(NatalAspect).where(NatalAspect.chart_id == chart.id)).all()
        planet_details = [{
            **p.detail,
            "body": p.body,
            "name_cn": p.detail.get("name_cn") or BODY_NAMES.get(p.body, p.body),
            "longitude": float(p.longitude),
            "sign": p.sign,
            "sign_degree": float(p.sign_degree),
            "house": p.house,
            "is_retrograde": p.is_retrograde,
        } for p in planets]
        return {
            "engine_type": "astrology",
            "input": chart.input_snapshot,
            "house_system": chart.house_system,
            "sun_sign": chart.sun_sign,
            "moon_sign": chart.moon_sign,
            "ascendant_sign": chart.ascendant_sign,
            "midheaven_sign": chart.midheaven_sign,
            "planets": planet_details,
            "distributions": compute_distributions(planet_details),
            "houses": [{
                "house_number": h.house_number,
                "cusp_longitude": float(h.cusp_longitude),
                "sign": h.sign,
                "sign_degree": float(h.sign_degree),
            } for h in houses],
            "aspects": [{
                "body_a": a.body_a,
                "body_b": a.body_b,
                "body_a_name": BODY_NAMES.get(a.body_a, a.body_a),
                "body_b_name": BODY_NAMES.get(a.body_b, a.body_b),
                "aspect_type": a.aspect_type,
                "aspect_name": ASPECT_NAMES.get(a.aspect_type, a.aspect_type),
                "angle": float(a.angle),
                "orb": float(a.orb),
                "strength": float(a.strength),
            } for a in aspects],
        }
    raise fail("未知的命理体系", 400, 400)


def load_current_chart(db: Session, engine: str, profile_id: uuid.UUID):
    """取档案当前生效的命盘，供报告与议题识别复用。"""
    model = {"bazi": BaziChart, "ziwei": ZiweiChart, "astrology": NatalChart}.get(engine)
    if model is None:
        return None
    return db.scalar(
        select(model)
        .where(model.profile_id == profile_id, model.is_current.is_(True))
        .order_by(model.created_at.desc())
    )


@router.get("/charts/{engine}/{chart_id}/topics")
def get_chart_topics(engine: str, chart_id: uuid.UUID, user=Depends(get_current_user), db: Session = Depends(get_db)):
    """命盘关键议题：规则化事实，免费可见；付费解锁的是逐条解读。"""
    payload = get_chart(engine, chart_id, user, db)
    topics = build_topics(engine, payload["data"]["result"])
    return ok({"engine": engine, "count": len(topics), "topics": topics})


@router.get("/charts/{engine}/{chart_id}")
def get_chart(engine: str, chart_id: uuid.UUID, user=Depends(get_current_user), db: Session = Depends(get_db)):
    """回看已落库的命盘：从结构化表重建与排盘接口一致的 result 结构。"""
    if engine == "bazi":
        chart = db.get(BaziChart, chart_id)
        if not chart:
            raise fail("命盘不存在", 404, 404)
        profile = get_owned_profile(db, chart.profile_id, user.id)
    elif engine == "ziwei":
        chart = db.get(ZiweiChart, chart_id)
        if not chart:
            raise fail("命盘不存在", 404, 404)
        profile = get_owned_profile(db, chart.profile_id, user.id)
    elif engine == "astrology":
        chart = db.get(NatalChart, chart_id)
        if not chart:
            raise fail("命盘不存在", 404, 404)
        profile = get_owned_profile(db, chart.profile_id, user.id)
    else:
        raise fail("未知的命理体系", 400, 400)

    return ok({
        "chart_id": str(chart.id),
        "engine_type": engine,
        "rule_version": chart.rule_version,
        "engine_version": chart.engine_version,
        "is_current": chart.is_current,
        "calculated_at": chart.calculated_at.isoformat(),
        "profile": ProfileOut.model_validate(profile).model_dump(mode="json"),
        "result": reconstruct_result(db, engine, chart),
    })
