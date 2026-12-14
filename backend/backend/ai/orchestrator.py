"""AI 编排与输出校验。

核心约束：AI 只能解释计算引擎给出的事实，不能编造干支、星曜、行星位置、
牌面，也不能做疾病、死亡、投资收益、婚姻结局等确定性断言。
未配置大模型密钥时使用规则化解读（只复述事实，不生成命理结论）。
"""

from __future__ import annotations

import json
import time
from typing import Any

import httpx

from backend.core.config import settings
from backend.core.database import SessionLocal
from backend.models import AiUsageRecord

FORBIDDEN_PATTERNS = [
    "一定会", "必然会", "必定", "注定", "确诊", "患有", "会得病", "寿命", "死于",
    "稳赚", "必赚", "保证收益", "一定离婚", "必定离婚", "一定会结婚",
]

SYSTEM_PROMPT = """你是知命平台的命理解释器。
硬性规则：
1. 只能使用【结构化事实】与【关键议题】中给出的计算结果，不得新增、改写任何干支、五行、星曜、宫位、行星、相位、牌面或数值。
2. 不得做疾病、死亡、投资收益、婚姻结局等确定性断言，不得使用恐惧营销。
3. 不得替代医疗、法律、投资等专业意见。
4. 以温和、具体、可操作的语言解释，明确区分“计算结果”与“可能的主观感受”。
5. 若事实不足，直接说明不足，不得猜测。
6. 按【关键议题】逐条输出，每条用二级标题，标题保持议题原文。
"""


def build_facts_block(explain_result: dict[str, Any]) -> str:
    lines = []
    for fact in explain_result.get("facts", []):
        value = fact["value"]
        if not isinstance(value, str):
            value = json.dumps(value, ensure_ascii=False)
        lines.append(f"- {fact['label']}：{value}")
    for limitation in explain_result.get("limitations", []):
        lines.append(f"- 限制：{limitation}")
    return "\n".join(lines)


def validate_output(text: str) -> tuple[bool, list[str]]:
    hits = [p for p in FORBIDDEN_PATTERNS if p in text]
    return (not hits), hits


def check_engine_facts(text: str, explain_result: dict[str, Any]) -> list[str]:
    """基础一致性检查：关键专业名词必须来自事实清单。"""
    issues: list[str] = []
    facts_text = build_facts_block(explain_result)
    for token in ["化禄", "化权", "化科", "化忌", "天同", "紫微", "贪狼", "廉贞", "太阴", "天机"]:
        if token in text and token not in facts_text:
            issues.append(f"输出包含事实清单中未出现的星曜/四化：{token}")
    return issues


def rules_interpret(
    explain_result: dict[str, Any],
    question: str | None = None,
    topics: list[dict[str, str]] | None = None,
) -> str:
    """规则化解读：按议题组织事实与术语释义，不输出命理判断。"""
    facts = explain_result.get("facts", [])
    engine_name = {
        "bazi": "八字", "ziwei": "紫微斗数", "tarot": "塔罗", "astrology": "西方占星",
        "relationship": "双人合盘",
    }.get(explain_result.get("engine_type", ""), "命理")

    lines = [f"这是一份基于{engine_name}计算结果的解读。以下内容只复述结构化计算结果，不构成确定性预测。", ""]

    if topics:
        lines.append("## 逐条议题解读")
        lines.append("")
        for topic in topics:
            lines.append(f"### {topic['title']}")
            lines.append(f"依据：{topic['basis']}")
            term = _lookup_term(topic)
            if term:
                lines.append(f"{term['summary']}。{term['detail']}（出处：{term['source']}）")
            lines.append("这一条只说明命盘里算出了什么，好坏判断留给你自己。")
            lines.append("")
    else:
        lines.append("## 命盘事实")
        for fact in facts[:12]:
            value = fact["value"]
            if isinstance(value, (dict, list)):
                value = json.dumps(value, ensure_ascii=False)
            lines.append(f"- **{fact['label']}**：{value}")
        lines.append("")

    if question:
        lines.append("## 针对你的问题")
        lines.append(f"你问的是：“{question}”。上面的事实可作为思考线索；请结合实际处境自行判断，本平台不替你做决定。")
        lines.append("")

    lines.append("## 使用提示")
    for limitation in explain_result.get("limitations", []):
        lines.append(f"- {limitation}")
    lines.append("- 本内容仅供娱乐与自我探索参考，不构成医疗、法律、投资等专业意见。")
    return "\n".join(lines)


def _lookup_term(topic: dict[str, str]) -> dict[str, Any] | None:
    """按议题标题里的术语名去释义库查一条，不命中就留空。"""
    from backend.content.terms import CATEGORIES, get_term

    category = topic.get("category", "")
    if category not in CATEGORIES:
        return None
    title = topic.get("title", "")
    for term_name in _TERM_NAMES.get(category, ()):
        if term_name in title:
            return get_term(category, term_name)
    return None


_TERM_NAMES = {
    "十神": ("比肩", "劫财", "食神", "伤官", "偏财", "正财", "七杀", "正官", "偏印", "正印"),
    "神煞": ("天乙贵人", "文昌贵人", "禄神", "羊刃", "驿马", "桃花", "华盖"),
    "格局": ("正官格", "七杀格", "正印格", "偏印格", "食神格", "伤官格",
             "正财格", "偏财格", "建禄格", "月刃格"),
    "五行": ("木", "火", "土", "金", "水"),
    "紫微主星": ("紫微", "天机", "太阳", "武曲", "天同", "廉贞", "天府", "太阴",
                "贪狼", "巨门", "天相", "天梁", "七杀", "破军"),
    "紫微十二宫": ("命宫", "兄弟", "夫妻", "子女", "财帛", "疾厄", "迁移", "仆役",
                  "官禄", "田宅", "福德", "父母"),
    "四化": ("化禄", "化权", "化科", "化忌"),
    "占星行星": ("太阳", "月亮", "水星", "金星", "火星", "木星", "土星",
                "天王星", "海王星", "冥王星"),
    "占星相位": ("合相", "六合", "刑相", "拱相", "对相", "梅花相", "半刑", "补八分相"),
    "黄道十二宫": ("白羊", "金牛", "双子", "巨蟹", "狮子", "处女", "天秤", "天蝎",
                  "射手", "摩羯", "水瓶", "双鱼"),
}


def llm_interpret(
    explain_result: dict[str, Any],
    question: str | None,
    persona: str,
    topics: list[dict[str, str]] | None = None,
) -> tuple[str, dict[str, Any]]:
    """OpenAI 兼容接口调用（需配置密钥）。"""
    facts = build_facts_block(explain_result)
    topic_block = "\n".join(f"- 【{t['category']}】{t['title']}｜依据：{t['basis']}" for t in (topics or []))
    user_prompt = (
        f"【结构化事实】\n{facts}\n\n"
        f"【关键议题】\n{topic_block or '（无）'}\n\n"
        f"【用户问题】\n{question or '请逐条解读上述关键议题'}\n\n"
        f"【角色风格】\n{persona}"
    )
    started = time.perf_counter()
    with httpx.Client(timeout=settings.ai_timeout) as client:
        resp = client.post(
            f"{settings.ai_base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {settings.ai_api_key}", "Content-Type": "application/json"},
            json={
                "model": settings.ai_model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                "max_tokens": settings.ai_max_tokens,
                "temperature": 0.6,
            },
        )
        resp.raise_for_status()
        body = resp.json()

    text = body["choices"][0]["message"]["content"].strip()
    usage = body.get("usage", {})
    meta = {
        "provider": "openai_compatible",
        "model": settings.ai_model,
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "completion_tokens": usage.get("completion_tokens", 0),
        "latency_ms": int((time.perf_counter() - started) * 1000),
    }
    return text, meta


def record_usage(user_id, meta: dict[str, Any], db_session=None) -> None:
    if not meta:
        return
    db = db_session or SessionLocal()
    try:
        db.add(AiUsageRecord(
            user_id=user_id,
            provider=meta.get("provider", "rules"),
            model_name=meta.get("model", "rules"),
            prompt_tokens=meta.get("prompt_tokens", 0),
            completion_tokens=meta.get("completion_tokens", 0),
            cost_cny=meta.get("cost_cny", 0.0),
            latency_ms=meta.get("latency_ms"),
            status=meta.get("status", "succeeded"),
        ))
        db.commit()
    finally:
        if db_session is None:
            db.close()


def generate_interpretation(
    explain_result: dict[str, Any],
    question: str | None = None,
    persona: str = "温和、清晰、克制",
    user_id=None,
    db_session=None,
    topics: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """统一入口：生成解释，并做输出校验。失败时回退为规则化解读。"""
    meta: dict[str, Any] = {"provider": "rules", "model": "rules", "status": "succeeded"}
    text = rules_interpret(explain_result, question, topics)

    if settings.ai_provider == "openai_compatible" and settings.ai_api_key:
        try:
            candidate, meta = llm_interpret(explain_result, question, persona, topics)
            valid, hits = validate_output(candidate)
            fact_issues = check_engine_facts(candidate, explain_result)
            if valid and not fact_issues:
                text = candidate
            else:
                meta["status"] = "rejected"
                meta["reject_reason"] = {"forbidden": hits, "fact_issues": fact_issues}
                text = rules_interpret(explain_result, question, topics)
                text += "\n\n> 模型输出未通过一致性校验，已自动回退为规则化解读。"
        except Exception as exc:  # noqa: BLE001 - 模型不可用时必须回退
            meta = {"provider": "openai_compatible", "model": settings.ai_model, "status": "failed"}
            text = rules_interpret(explain_result, question, topics)
            text += "\n\n> 模型服务暂不可用，已切换为规则化解读。"

    record_usage(user_id, meta, db_session)
    return {"text": text, "meta": meta}
