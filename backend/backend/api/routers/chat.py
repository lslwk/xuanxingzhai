"""AI 命理师角色与对话接口。"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.ai.orchestrator import generate_interpretation
from backend.ai.topics import build_topics
from backend.api.routers.calc import load_current_chart, reconstruct_result
from backend.api.schemas import ChatMessageCreate, ChatSessionCreate
from backend.api.utils import fail, get_owned_profile, ok
from backend.core.database import get_db
from backend.core.security import require_registered
from backend.models import AiAgent, AiAgentVersion, ChatMessage, ChatSession
from backend.memberships.entitlements import AI_ENTITLEMENT, InsufficientEntitlement, consume
from backend.reports.service import build_explain

router = APIRouter(prefix="/agents", tags=["AI 命理师"])


@router.get("")
def list_agents(db: Session = Depends(get_db)):
    agents = db.scalars(select(AiAgent).where(AiAgent.is_active.is_(True)).order_by(AiAgent.sort_order)).all()
    return ok([
        {
            "id": str(a.id), "code": a.code, "name": a.name, "avatar_url": a.avatar_url,
            "summary": a.summary, "specialties": a.specialties,
            "membership_tier": a.membership_tier, "allowed_engines": a.allowed_engines,
        }
        for a in agents
    ])


@router.get("/sessions")
def list_sessions(user=Depends(require_registered), db: Session = Depends(get_db)):
    sessions = db.scalars(
        select(ChatSession).where(ChatSession.user_id == user.id)
        .order_by(ChatSession.created_at.desc()).limit(50)
    ).all()
    return ok([
        {
            "id": str(s.id), "title": s.title, "topic": s.topic,
            "engine_type": s.engine_type, "created_at": s.created_at.isoformat(),
        }
        for s in sessions
    ])


@router.get("/{code}")
def get_agent(code: str, db: Session = Depends(get_db)):
    agent = db.scalar(select(AiAgent).where(AiAgent.code == code))
    if not agent:
        raise fail("角色不存在", 404, 404)
    version = db.scalar(
        select(AiAgentVersion).where(AiAgentVersion.agent_id == agent.id, AiAgentVersion.is_current.is_(True))
    )
    return ok({
        "id": str(agent.id), "code": agent.code, "name": agent.name,
        "avatar_url": agent.avatar_url, "summary": agent.summary,
        "persona": agent.persona, "specialties": agent.specialties,
        "membership_tier": agent.membership_tier,
        "system_prompt": version.system_prompt if version else agent.persona,
    })


@router.post("/sessions", status_code=201)
def create_session(
    payload: ChatSessionCreate,
    user=Depends(require_registered),
    db: Session = Depends(get_db),
):
    agent = db.scalar(select(AiAgent).where(AiAgent.code == payload.agent_code))
    if not agent or not agent.is_active:
        raise fail("角色不存在或已下架", 404, 404)
    if payload.profile_id:
        get_owned_profile(db, payload.profile_id, user.id)
    session = ChatSession(
        user_id=user.id, agent_id=agent.id, profile_id=payload.profile_id,
        engine_type=payload.engine_type or (agent.specialties[0] if agent.specialties else None),
        topic=payload.topic, title=payload.title or f"与{agent.name}的对话",
    )
    db.add(session)
    db.commit()
    return ok({"id": session.id, "agent_code": agent.code, "title": session.title})


@router.get("/sessions/{session_id}")
def get_session(session_id: uuid.UUID, user=Depends(require_registered), db: Session = Depends(get_db)):
    session = db.get(ChatSession, session_id)
    if not session or session.user_id != user.id:
        raise fail("会话不存在", 404, 404)
    messages = db.scalars(
        select(ChatMessage).where(ChatMessage.session_id == session.id).order_by(ChatMessage.created_at)
    ).all()
    return ok({
        "id": str(session.id), "title": session.title, "engine_type": session.engine_type,
        "messages": [{"role": m.role, "content": m.content, "created_at": m.created_at.isoformat()} for m in messages],
    })


@router.post("/sessions/{session_id}/messages")
def send_message(
    session_id: uuid.UUID,
    payload: ChatMessageCreate,
    user=Depends(require_registered),
    db: Session = Depends(get_db),
):
    session = db.get(ChatSession, session_id)
    if not session or session.user_id != user.id:
        raise fail("会话不存在", 404, 404)

    db.add(ChatMessage(session_id=session.id, role="user", content=payload.content,
                       created_at=datetime.now(timezone.utc)))
    db.flush()
    try:
        consume(db, user.id, AI_ENTITLEMENT, note="AI 命理师对话")
    except InsufficientEntitlement:
        db.rollback()
        raise fail("AI 命理师对话次数不足，请购买次数包或开通会员", 402, 402) from None

    explain = None
    if session.profile_id and session.engine_type in ("bazi", "ziwei", "astrology", "tarot"):
        try:
            explain = build_explain(db, session.engine_type, session.profile_id, user_id=user.id)
        except Exception:  # noqa: BLE001 - 无命盘时仍可对话，但不引用专业数据
            explain = None
    if explain is None:
        explain = {
            "engine_type": "general", "facts": [],
            "limitations": ["当前会话未关联命盘，回答不得引用任何命理计算结果"],
        }

    agent = db.get(AiAgent, session.agent_id)
    topics = None
    if session.profile_id and session.engine_type in ("bazi", "ziwei", "astrology"):
        chart = load_current_chart(db, session.engine_type, session.profile_id)
        if chart:
            topics = build_topics(session.engine_type, reconstruct_result(db, session.engine_type, chart))
    generated = generate_interpretation(
        explain, question=payload.content,
        persona=agent.persona if agent else "温和、清晰、克制",
        user_id=user.id,
        db_session=db,
        topics=topics,
    )
    answer = ChatMessage(
        session_id=session.id, role="assistant", content=generated["text"],
        created_at=datetime.now(timezone.utc),
        model_name=generated["meta"].get("model"),
        citations={"facts": explain.get("facts", [])},
    )
    db.add(answer)
    session.last_message_at = datetime.now(timezone.utc)
    db.commit()
    return ok({"role": "assistant", "content": answer.content, "meta": generated["meta"]})
