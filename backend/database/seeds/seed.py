"""基础数据种子：规则版本、牌库、AI 角色、商品、报告模板。

用法：
    python -m database.seeds.seed
幂等：按唯一键存在则跳过，可重复执行。
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.database import SessionLocal, blind_index
from backend.core.security import hash_password
from backend.engines.astrology.engine import astrology_engine
from backend.engines.bazi.engine import bazi_engine
from backend.engines.tarot import TAROT_CARDS
from backend.engines.tarot.spreads import SPREADS
from backend.engines.ziwei.engine import ziwei_engine
from backend.models import (
    AiAgent,
    AiAgentVersion,
    EngineRuleVersion,
    ModelProvider,
    Product,
    ProductPrice,
    PromptVersion,
    ReportTemplate,
    SystemConfig,
    TarotCard,
    TarotDeck,
    TarotSpread,
    User,
    UserAuthIdentity,
    UserSetting,
)

DEMO_ADMIN_EMAIL = "admin@zhiming.cn"
DEMO_ADMIN_PASSWORD = "Zhiming@2026"


def _get_or_create(db: Session, model, key: dict, values: dict):
    stmt = select(model)
    for k, v in key.items():
        stmt = stmt.where(getattr(model, k) == v)
    obj = db.scalars(stmt).first()
    if obj:
        return obj, False
    obj = model(**key, **values)
    db.add(obj)
    db.flush()
    return obj, True


def seed_rule_versions(db: Session) -> None:
    rows = [
        (bazi_engine.engine_type, bazi_engine.rule_version, bazi_engine.engine_version, None,
         "历法/四柱/十神/藏干/纳音/大运基于 lunar-python；真太阳时、五行评分、神煞标记、流月为本项目规则",
         {"zi_day_rule": ["zi_chu", "zi_zheng"], "true_solar_time": True}),
        (ziwei_engine.engine_type, ziwei_engine.rule_version, ziwei_engine.engine_version, "zhongzhou",
         "iztro（MIT）排盘内核；支持中州派/三合派/节气派与子初/子正换日",
         {"schools": ["zhongzhou", "sanhe", "jieqi"], "day_divide": ["forward", "current"]}),
        ("tarot", "tarot-2026.1", "zw-tarot-py-1.0", None,
         "78 张韦特体系牌义为本项目原创中文内容；服务端安全随机数与不放回抽样",
         {"rng": "secrets.SystemRandom", "reversal_probability": 0.5}),
        (astrology_engine.engine_type, astrology_engine.rule_version, astrology_engine.engine_version, None,
         "Astronomy Engine（MIT）地心黄道视位置；Porphyry/Equal/Whole Sign 宫位制",
         {"house_systems": ["porphyry", "equal", "whole_sign"], "note": "不含北交点等虚点"}),
    ]
    for engine_type, rule_version, engine_version, school, note, rules in rows:
        _get_or_create(
            db, EngineRuleVersion,
            {"engine_type": engine_type, "rule_version": rule_version},
            {"engine_version": engine_version, "school": school,
             "description": note, "rules": rules,
             "source_note": "详见 docs/ENGINES.md", "is_active": True},
        )


def seed_tarot(db: Session) -> None:
    deck, _ = _get_or_create(
        db, TarotDeck, {"code": "rider_waite_cn"},
        {"name": "韦特体系·中文解读版", "description": "78 张牌，正逆位关键词与释义为本项目原创内容",
         "card_count": 78, "is_active": True,
         "license_note": "韦特牌体系视觉元素属公共领域；中文释义为本项目原创"},
    )
    for card in TAROT_CARDS:
        values = {k: v for k, v in card.items() if k != "card_index"}
        obj, _ = _get_or_create(db, TarotCard, {"deck_id": deck.id, "card_index": card["card_index"]}, values)
        for k, v in values.items():
            setattr(obj, k, v)
    for spread in SPREADS:
        _get_or_create(
            db, TarotSpread, {"code": spread["code"]},
            {"name_cn": spread["name_cn"], "description": spread["description"],
             "card_count": len(spread["positions"]), "positions": spread["positions"],
             "is_active": True},
        )


def seed_ai(db: Session) -> None:
    provider, _ = _get_or_create(
        db, ModelProvider, {"code": "rules"},
        {"name": "本地规则化解读（无需密钥）",
         "compliance_note": "仅复述计算引擎输出的结构化事实，不生成任何命理事实", "is_active": True},
    )
    _get_or_create(
        db, ModelProvider, {"code": "openai_compatible"},
        {"name": "OpenAI 兼容接口（需配置密钥）",
         "compliance_note": "生产企业需评估模型供应商与数据处理方式的合规性", "is_active": False},
    )
    _get_or_create(
        db, PromptVersion, {"prompt_key": "bazi_interpretation", "version": "1.0"},
        {"content": "仅依据提供的结构化命盘事实进行解释，不得编造或改写干支、五行、星曜、牌面。",
         "variables": ["facts", "question"], "is_active": True},
    )
    agents = [
        ("xingming", "星明", "温和清晰的八字与紫微解读者",
         "以结构化命盘为依据，语言平和，不做绝对化预测。", ["bazi", "ziwei"], "free"),
        ("qingci", "清辞", "擅长情感与塔罗议题的倾听者",
         "重视用户提问语境，强调关系中的主动选择，不进行恐吓式判断。", ["tarot", "relationship"], "free"),
        ("chengyu", "承宇", "偏理性的占星与职业议题顾问",
         "只引用行星、宫位、相位的计算结果，避免确定性结论。", ["astrology"], "premium"),
    ]
    for code, name, summary, persona, engines, tier in agents:
        agent, _ = _get_or_create(
            db, AiAgent, {"code": code},
            {"name": name, "summary": summary, "persona": persona, "specialties": engines,
             "membership_tier": tier, "allowed_engines": engines, "knowledge_scope": engines,
             "is_active": True, "sort_order": 100},
        )
        _get_or_create(
            db, AiAgentVersion, {"agent_id": agent.id, "version": "1.0"},
            {"system_prompt": persona + "\n硬性约束：不得编造专业数据；不宣称确定性疾病、死亡、投资收益或婚姻结局。",
             "tool_whitelist": engines, "is_current": True},
        )


def seed_commerce(db: Session) -> None:
    # 定价说明：单份报告 39–69 元；高级会员 38 元/月，
    # 相当于每月一份报告的钱但解锁全部报告与无限 AI 对话，作为主锚点。
    products = [
        ("bazi_deep_report", "八字深度报告", "report", "bazi", "report_unlock", 1, 39.0),
        ("ziwei_deep_report", "紫微深度报告", "report", "ziwei", "report_unlock", 1, 49.0),
        ("tarot_topic_report", "塔罗专题解读", "report", "tarot", "report_unlock", 1, 19.0),
        ("astro_natal_report", "本命星盘报告", "report", "astrology", "report_unlock", 1, 39.0),
        ("relationship_report", "双人合盘报告", "report", "relationship", "report_unlock", 1, 69.0),
        ("premium_membership", "高级会员（月）", "membership", None, "membership", 1, 38.0),
        ("exclusive_membership", "尊享会员（月）", "membership", None, "membership", 1, 98.0),
        ("ai_credit_pack", "AI 对话次数包（20 次）", "credit", None, "ai_credits", 20, 39.0),
    ]
    for idx, (code, name, category, engine, entitlement, amount, price) in enumerate(products):
        product, created = _get_or_create(
            db, Product, {"code": code},
            {"name": name, "category": category, "engine_type": engine,
             "description": f"{name}：解锁对应命盘的逐条议题解读" if category == "report"
             else f"{name}：会员期内报告与 AI 对话不限次" if category == "membership"
             else f"{name}：AI 命理师多轮对话",
             "entitlement_type": entitlement, "entitlement_amount": amount,
             "status": "active", "sort_order": idx * 10},
        )
        if not created:
            product.name = name
            product.description = f"{name}：解锁对应命盘的逐条议题解读" if category == "report" \
                else f"{name}：会员期内报告与 AI 对话不限次" if category == "membership" \
                else f"{name}：AI 命理师多轮对话"
        duration = 30 if category == "membership" else None
        existing_price = db.scalars(
            select(ProductPrice).where(
                ProductPrice.product_id == product.id, ProductPrice.price_code == "standard")
        ).first()
        if existing_price:
            existing_price.amount_cny = price
            existing_price.duration_days = duration
            existing_price.is_active = True
        else:
            db.add(ProductPrice(
                product_id=product.id, price_code="standard",
                amount_cny=price, duration_days=duration, is_active=True,
            ))

    templates = [
        ("bazi_full", "八字完整命盘解读", "bazi", "full"),
        ("ziwei_palaces", "紫微十二宫解读", "ziwei", "full"),
        ("tarot_reading", "塔罗牌阵综合解读", "tarot", "topic"),
        ("astro_natal", "本命盘综合报告", "astrology", "full"),
        ("relationship_synastry", "双人关系合盘报告", "relationship", "full"),
    ]
    for code, name, engine, rtype in templates:
        _get_or_create(
            db, ReportTemplate, {"code": code},
            {"name": name, "engine_type": engine, "report_type": rtype,
             "sections": ["核心结构", "优势与挑战", "阶段建议"],
             "prompt_key": f"{engine}_interpretation", "is_active": True},
        )

    _get_or_create(
        db, SystemConfig, {"config_key": "compliance_disclaimer"},
        {"config_value": {"text": "本平台内容仅供娱乐与自我探索参考，不构成医疗、法律、投资等专业意见。",
                          "age_limit": 18},
         "description": "免责声明与年龄限制", "is_public": True},
    )
    _get_or_create(
        db, SystemConfig, {"config_key": "free_quota"},
        {"config_value": {"bazi_per_day": 3, "tarot_per_day": 3, "ai_messages_per_day": 5},
         "description": "免费额度（开发占位）", "is_public": True},
    )


def seed_admin(db: Session) -> None:
    user, created = _get_or_create(
        db, User, {"email": DEMO_ADMIN_EMAIL},
        {"nickname": "系统管理员", "status": "active", "is_admin": True,
         "phone_index": None},
    )
    if created:
        _get_or_create(
            db, UserAuthIdentity,
            {"provider": "email", "provider_user_id": DEMO_ADMIN_EMAIL},
            {"user_id": user.id, "password_hash": hash_password(DEMO_ADMIN_PASSWORD), "is_verified": True},
        )
        _get_or_create(db, UserSetting, {"user_id": user.id}, {})


def run() -> None:
    db: Session = SessionLocal()
    try:
        seed_rule_versions(db)
        seed_tarot(db)
        seed_ai(db)
        seed_commerce(db)
        seed_admin(db)
        db.commit()
        print("种子数据写入完成")
        print(f"管理员账号：{DEMO_ADMIN_EMAIL} / {DEMO_ADMIN_PASSWORD}（仅开发环境）")
    finally:
        db.close()


if __name__ == "__main__":
    run()
