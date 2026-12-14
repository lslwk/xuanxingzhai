"""报告与异步任务接口。"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.ai.orchestrator import generate_interpretation
from backend.ai.topics import build_topics
from backend.api.routers.calc import load_current_chart, reconstruct_result
from backend.api.schemas import ReportCreate, ReportOut, TaskOut
from backend.api.utils import fail, get_owned_profile, ok
from backend.core.database import SessionLocal, get_db
from backend.core.security import require_registered
from backend.engines.astrology import astrology_engine
from backend.engines.bazi import bazi_engine
from backend.engines.tarot import tarot_engine
from backend.engines.ziwei import ziwei_engine
from backend.memberships.entitlements import (
    InsufficientEntitlement,
    REPORT_ENTITLEMENT,
    consume,
    refund,
)
from backend.models import (
    AiTask,
    BaziChart,
    DivinationCardDraw,
    DivinationRecord,
    NatalAspect,
    NatalChart,
    NatalHouse,
    NatalPlanet,
    Report,
    TarotCard,
    TarotSpread,
    ZiweiChart,
    ZiweiPalace,
    ZiweiStar,
)

router = APIRouter(prefix="/reports", tags=["报告"])


def build_explain(
    db: Session, engine_type: str, profile_id: uuid.UUID,
    target_id: uuid.UUID | None = None, user_id: uuid.UUID | None = None,
) -> dict:
    """从已落库的命盘重建事实清单，确保报告引用的是真实计算结果。"""
    if engine_type == "bazi":
        chart = db.get(BaziChart, target_id) if target_id else db.scalar(
            select(BaziChart).where(BaziChart.profile_id == profile_id, BaziChart.is_current.is_(True))
            .order_by(BaziChart.created_at.desc())
        )
        if not chart:
            raise fail("尚未生成八字命盘，请先执行排盘", 404, 404)
        result = {
            "pillars": chart.pillars, "five_elements": chart.five_elements,
            "ten_gods": chart.ten_gods, "shen_sha": chart.shen_sha,
            "luck_cycles": chart.luck_cycles, "input": chart.input_snapshot,
        }
        # 复用 explain 需要完整字段，直接构造事实
        return {
            "engine_type": "bazi", "rule_version": chart.rule_version,
            "engine_version": chart.engine_version,
            "facts": [
                {"label": "四柱", "value": " ".join(chart.pillars[k]["gan_zhi"] for k in ("year", "month", "day", "hour"))},
                {"label": "日主", "value": chart.pillars["day"]["stem"]},
                {"label": "五行分布", "value": chart.five_elements["percentages"]},
                {"label": "十神", "value": chart.ten_gods},
                {"label": "神煞标记", "value": chart.shen_sha},
                {"label": "大运（前4步）", "value": chart.luck_cycles.get("da_yun", [])[:4]},
            ],
            "limitations": ["神煞仅作标记，不作确定性判断"],
        }

    if engine_type == "ziwei":
        chart = db.get(ZiweiChart, target_id) if target_id else db.scalar(
            select(ZiweiChart).where(ZiweiChart.profile_id == profile_id, ZiweiChart.is_current.is_(True))
            .order_by(ZiweiChart.created_at.desc())
        )
        if not chart:
            raise fail("尚未生成紫微命盘", 404, 404)
        palaces = db.scalars(select(ZiweiPalace).where(ZiweiPalace.chart_id == chart.id)).all()
        stars = db.scalars(select(ZiweiStar).where(ZiweiStar.chart_id == chart.id)).all()
        facts = [
            {"label": "五行局", "value": chart.ju_shu},
            {"label": "命宫", "value": chart.ming_gong},
            {"label": "身宫", "value": chart.shen_gong},
            {"label": "流派", "value": chart.school},
            {"label": "四化", "value": chart.si_hua},
        ]
        for p in palaces:
            names = [s.star_name for s in stars if s.palace_branch == p.branch and s.star_type == "major"]
            if names:
                facts.append({"label": f"{p.palace_name}主星", "value": names})
        return {
            "engine_type": "ziwei", "rule_version": chart.rule_version,
            "engine_version": chart.engine_version, "facts": facts,
            "limitations": ["星曜位置由 iztro 规则内核计算，AI 不得改写"],
        }

    if engine_type == "astrology":
        chart = db.get(NatalChart, target_id) if target_id else db.scalar(
            select(NatalChart).where(NatalChart.profile_id == profile_id, NatalChart.is_current.is_(True))
            .order_by(NatalChart.created_at.desc())
        )
        if not chart:
            raise fail("尚未生成本命星盘", 404, 404)
        planets = db.scalars(select(NatalPlanet).where(NatalPlanet.chart_id == chart.id)).all()
        aspects = db.scalars(select(NatalAspect).where(NatalAspect.chart_id == chart.id)).all()
        return {
            "engine_type": "astrology", "rule_version": chart.rule_version,
            "engine_version": chart.engine_version,
            "facts": [
                {"label": "太阳", "value": chart.sun_sign},
                {"label": "月亮", "value": chart.moon_sign},
                {"label": "上升", "value": chart.ascendant_sign},
                {"label": "中天", "value": chart.midheaven_sign},
                {"label": "行星位置", "value": [f"{p.name_cn if hasattr(p, 'name_cn') else p.body} {p.sign}{p.sign_degree}° 第{p.house}宫" for p in planets]},
                {"label": "主要相位", "value": [f"{a.body_a}-{a.body_b} {a.aspect_type}" for a in aspects[:10]]},
            ],
            "limitations": ["未计算北交点等虚点"],
        }

    if engine_type == "tarot":
        record = db.get(DivinationRecord, target_id) if target_id else db.scalar(
            select(DivinationRecord).where(DivinationRecord.user_id == user_id)
            .order_by(DivinationRecord.created_at.desc())
        )
        if not record:
            raise fail("尚未进行塔罗抽牌", 404, 404)
        draws = db.scalars(
            select(DivinationCardDraw).where(DivinationCardDraw.record_id == record.id)
            .order_by(DivinationCardDraw.position_index)
        ).all()
        facts = []
        for d in draws:
            card = db.get(TarotCard, d.card_id)
            facts.append({
                "label": d.position_name + ("（逆位）" if d.is_reversed else "（正位）"),
                "value": f"{card.name_cn if card else '未知牌'}：{'、'.join(card.reversed_keywords if d.is_reversed else card.upright_keywords) if card else ''}",
            })
        spread = db.get(TarotSpread, record.spread_id)
        return {
            "engine_type": "tarot", "rule_version": record.rule_version,
            "engine_version": record.engine_version,
            "facts": facts, "limitations": ["塔罗用于娱乐与自我反思，不作决策依据"],
        }

    raise fail(f"暂不支持的报告类型：{engine_type}", 400, 400)


def run_report_task(task_id: uuid.UUID, report_id: uuid.UUID, user_id: uuid.UUID) -> None:
    db = SessionLocal()
    try:
        task = db.get(AiTask, task_id)
        report = db.get(Report, report_id)
        if not task or not report:
            return
        task.status, task.started_at = "running", datetime.now(timezone.utc)
        db.flush()

        explain = build_explain(db, report.engine_type, report.profile_id, user_id=user_id)
        chart = load_current_chart(db, report.engine_type, report.profile_id)
        topics = build_topics(
            report.engine_type,
            reconstruct_result(db, report.engine_type, chart) if chart else {},
        )
        question = task.payload.get("question")
        result = generate_interpretation(explain, question=question, user_id=user_id, db_session=db, topics=topics)

        report.content_json = {
            "sections": [
                {"title": "逐条议题解读", "body": result["text"]},
            ],
            "topics": topics,
            "rule_version": explain.get("rule_version"),
            "engine_version": explain.get("engine_version"),
            "facts": explain["facts"],
            "model_meta": result["meta"],
        }
        report.status = "ready"
        report.rule_version = explain.get("rule_version")
        report.model_name = result["meta"].get("model")
        task.status = "succeeded"
        task.result = {"report_id": str(report_id)}
        task.finished_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:  # noqa: BLE001 - 任务失败必须落库
        db.rollback()
        task = db.get(AiTask, task_id)
        report = db.get(Report, report_id)
        if task:
            task.status, task.error = "failed", str(exc)
            task.finished_at = datetime.now(timezone.utc)
        if report:
            report.status = "failed"
            # 生成失败必须退回已扣的权益，否则用户白扣一次
            refund(db, user_id, REPORT_ENTITLEMENT, report_id=report_id,
                   idempotency_key=f"report-refund:{report_id}", note="报告生成失败退回")
        db.commit()
    finally:
        db.close()


@router.post("", status_code=202)
def create_report(
    payload: ReportCreate,
    background_tasks: BackgroundTasks,
    user=Depends(require_registered),
    db: Session = Depends(get_db),
):
    get_owned_profile(db, payload.profile_id, user.id)
    task = AiTask(
        user_id=user.id, task_type=f"report:{payload.engine_type}", status="pending",
        payload=payload.model_dump(mode="json"),
    )
    db.add(task)
    db.flush()
    report = Report(
        user_id=user.id, profile_id=payload.profile_id,
        report_type=payload.report_type, engine_type=payload.engine_type,
        title=payload.title or f"{payload.engine_type} 深度报告",
        status="generating", content_json={}, task_id=task.id,
    )
    db.add(report)
    db.flush()
    try:
        consume(db, user.id, REPORT_ENTITLEMENT, report_id=report.id,
                idempotency_key=f"report-consume:{report.id}", note="生成深度报告")
    except InsufficientEntitlement as exc:
        db.rollback()
        raise fail("生成深度报告需要购买报告权益或开通会员", 402, 402) from None
    db.commit()
    background_tasks.add_task(run_report_task, task.id, report.id, user.id)
    return ok({"task_id": task.id, "report_id": report.id, "status": "pending"})


@router.get("")
def list_reports(user=Depends(require_registered), db: Session = Depends(get_db)):
    reports = db.scalars(
        select(Report).where(Report.user_id == user.id).order_by(Report.created_at.desc()).limit(100)
    ).all()
    return ok([ReportOut.model_validate(r) for r in reports])


@router.get("/{report_id}")
def get_report(report_id: uuid.UUID, user=Depends(require_registered), db: Session = Depends(get_db)):
    report = db.get(Report, report_id)
    if not report or report.user_id != user.id:
        raise fail("报告不存在", 404, 404)
    return ok(ReportOut.model_validate(report))


@router.get("/tasks/{task_id}", response_model=TaskOut)
def get_task(task_id: uuid.UUID, user=Depends(require_registered), db: Session = Depends(get_db)):
    task = db.get(AiTask, task_id)
    if not task or (task.user_id and task.user_id != user.id):
        raise fail("任务不存在", 404, 404)
    return task
