"""老黄历与择日接口测试。"""

from __future__ import annotations

from datetime import date

from fastapi.testclient import TestClient

from backend.api.main import app

PREFIX = "/api/v1"

client = TestClient(app)


def test_calendar_day_is_public_and_complete() -> None:
    """黄历无需任何登录态。"""
    r = client.get(f"{PREFIX}/calendar/day", params={"date": "2026-12-08"})
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["date"] == "2026-12-08"
    for key in ("lunar", "gan_zhi", "na_yin", "yi", "ji", "chong", "sha",
                "peng_zu", "xiu", "zhi_xing", "ji_shen", "xiong_sha",
                "tian_shen", "wu_hou", "positions", "jie_qi"):
        assert key in d, key
    assert d["gan_zhi"]["day"] == "丙辰"
    assert d["jie_qi"]["current"] == "大雪"
    assert d["jie_qi"]["next"] == "冬至"


def test_calendar_day_defaults_to_today() -> None:
    r = client.get(f"{PREFIX}/calendar/day")
    assert r.status_code == 200
    assert r.json()["data"]["date"] == date.today().isoformat()


def test_calendar_purposes_listed() -> None:
    r = client.get(f"{PREFIX}/calendar/purposes")
    assert r.status_code == 200
    codes = {p["code"] for p in r.json()["data"]}
    assert {"marriage", "move", "open", "build"} <= codes


def test_auspicious_days_respect_yi_and_ji() -> None:
    r = client.get(f"{PREFIX}/calendar/auspicious",
                   params={"purpose": "marriage", "start": "2026-12-08", "days": 90})
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["label"] == "嫁娶"
    assert d["days"] == 90
    assert d["count"] == len(d["results"]) > 0
    for item in d["results"]:
        assert "嫁娶" in item["yi"]
        assert item["date"] >= "2026-12-08"


def test_auspicious_rejects_unknown_purpose() -> None:
    r = client.get(f"{PREFIX}/calendar/auspicious",
                   params={"purpose": "nope", "start": "2026-12-08", "days": 30})
    assert r.status_code == 400


def test_auspicious_days_range_is_bounded() -> None:
    r = client.get(f"{PREFIX}/calendar/auspicious",
                   params={"purpose": "marriage", "start": "2026-12-08", "days": 400})
    assert r.status_code == 422
