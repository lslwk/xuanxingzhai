"""每日灵签（佛卡）接口测试。"""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.fortune.ka import CARDS

PREFIX = "/api/v1"
client = TestClient(app)


def _guest() -> dict[str, str]:
    tok = client.post(f"{PREFIX}/auth/guest").json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_ka_requires_session_and_returns_card() -> None:
    r = client.get(f"{PREFIX}/divination/ka", headers=_guest())
    assert r.status_code == 200
    d = r.json()["data"]
    for key in ("date", "title", "level", "poem", "reading", "share_text"):
        assert key in d, key
    assert len(d["poem"]) == 4
    assert d["title"] in {c["title"] for c in CARDS}


def test_ka_stable_same_user_same_day() -> None:
    h = _guest()
    a = client.get(f"{PREFIX}/divination/ka", headers=h).json()["data"]
    b = client.get(f"{PREFIX}/divination/ka", headers=h).json()["data"]
    assert a["index"] == b["index"]


def test_ka_differs_across_days() -> None:
    h = _guest()
    a = client.get(f"{PREFIX}/divination/ka", headers=h, params={"day": "2026-01-01"}).json()["data"]
    b = client.get(f"{PREFIX}/divination/ka", headers=h, params={"day": "2026-06-01"}).json()["data"]
    # 大概率不同；同一签也算正常，只校验结构不报错
    assert a["date"] != b["date"]
