"""传统术语释义接口测试。"""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.api.main import app

PREFIX = "/api/v1"

client = TestClient(app)


def test_categories_are_public_and_cover_all_terms() -> None:
    r = client.get(f"{PREFIX}/content/categories")
    assert r.status_code == 200
    codes = {c["code"] for c in r.json()["data"]}
    assert {"ten_god", "shen_sha", "pattern", "ziwei_star", "planet"} <= codes


def test_terms_have_summary_detail_and_source() -> None:
    r = client.get(f"{PREFIX}/content/terms")
    assert r.status_code == 200
    terms = r.json()["data"]
    assert len(terms) >= 90
    for t in terms:
        assert t["name"] and t["summary"] and t["detail"] and t["source"]


def test_terms_filtered_by_category() -> None:
    r = client.get(f"{PREFIX}/content/terms", params={"category": "ten_god"})
    assert r.status_code == 200
    terms = r.json()["data"]
    assert len(terms) == 10
    assert {t["name"] for t in terms} == {
        "比肩", "劫财", "食神", "伤官", "偏财", "正财", "七杀", "正官", "偏印", "正印",
    }


def test_single_term_lookup() -> None:
    r = client.get(f"{PREFIX}/content/terms/ten_god/七杀")
    assert r.status_code == 200
    assert r.json()["data"]["name"] == "七杀"

    assert client.get(f"{PREFIX}/content/terms/ten_god/不存在").status_code == 404
    assert client.get(f"{PREFIX}/content/terms/nope/七杀").status_code == 400
    assert client.get(f"{PREFIX}/content/terms", params={"category": "nope"}).status_code == 400


def test_every_category_has_entries() -> None:
    codes = [c["code"] for c in client.get(f"{PREFIX}/content/categories").json()["data"]]
    for code in codes:
        r = client.get(f"{PREFIX}/content/terms", params={"category": code})
        assert r.status_code == 200
        assert r.json()["data"], code
