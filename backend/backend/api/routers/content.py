"""传统命理术语释义接口。

免费且无需注册：释义为公共知识，不涉及用户个人信息。
"""

from __future__ import annotations

from fastapi import APIRouter, Query

from backend.api.utils import fail, ok
from backend.content.terms import CATEGORIES, get_term, list_terms

router = APIRouter(prefix="/content", tags=["术语释义"])


@router.get("/categories")
def list_categories():
    return ok([{"code": code, "label": label} for code, label in CATEGORIES.items()])


@router.get("/terms")
def get_terms(category: str | None = Query(None)):
    if category is not None and category not in CATEGORIES:
        raise fail("未知的术语分类", 400, 400)
    return ok(list_terms(category))


@router.get("/terms/{category}/{name}")
def get_one_term(category: str, name: str):
    if category not in CATEGORIES:
        raise fail("未知的术语分类", 400, 400)
    term = get_term(category, name)
    if not term:
        raise fail("未收录该术语", 404, 404)
    return ok(term)
