"""游客模式：免注册浏览与免费排盘、高阶服务拦截与注册数据继承。"""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from backend.api.main import app


client = TestClient(app)
PREFIX = "/api/v1"


def _guest_headers() -> tuple[str, dict[str, str]]:
    res = client.post(f"{PREFIX}/auth/guest")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["is_guest"] is True
    token = body["access_token"]
    return token, {"Authorization": f"Bearer {token}"}


def test_public_pages_need_no_login():
    for path in ("/public/home", "/public/engines", "/public/guest-limits", "/agents", "/commerce/products"):
        res = client.get(f"{PREFIX}{path}")
        assert res.status_code == 200, (path, res.text)


def test_guest_calc_is_free_and_unlimited():
    guest_token, headers = _guest_headers()
    me = client.get(f"{PREFIX}/auth/me", headers=headers)
    assert me.json()["status"] == "guest"
    assert me.json()["is_guest"] is True

    profile = client.post(
        f"{PREFIX}/profiles", headers=headers,
        json={"display_name": "游客档案", "birth_data": {"birth_date": "1990-05-20", "birth_time": "12:00"}},
    )
    assert profile.status_code == 201, profile.text
    profile_id = profile.json()["data"]["id"]

    for engine in ("bazi", "ziwei", "astrology"):
        for _ in range(3):
            res = client.post(f"{PREFIX}/calc/{engine}", headers=headers, json={"profile_id": profile_id})
            assert res.status_code == 200, (engine, res.text)

    for _ in range(3):
        draw = client.post(f"{PREFIX}/calc/tarot", headers=headers, json={"spread_code": "single"})
        assert draw.status_code == 200, draw.text

    report = client.post(
        f"{PREFIX}/reports", headers=headers,
        json={"profile_id": profile_id, "engine_type": "bazi"},
    )
    assert report.status_code == 403
    assert report.json()["code"] == 4011

    email = f"guest_upgrade_{uuid.uuid4().hex[:8]}@example.com"
    registered = client.post(f"{PREFIX}/auth/register", json={
        "email": email, "password": "Test@12345",
        "accept_privacy_policy": True, "guest_token": guest_token,
    })
    assert registered.status_code == 200, registered.text
    new_headers = {"Authorization": f"Bearer {registered.json()['access_token']}"}

    profiles = client.get(f"{PREFIX}/profiles", headers=new_headers).json()["data"]
    assert any(p["id"] == profile_id for p in profiles)

    calc_again = client.post(f"{PREFIX}/calc/bazi", headers=new_headers, json={"profile_id": profile_id})
    assert calc_again.status_code == 200, calc_again.text

    report_again = client.post(
        f"{PREFIX}/reports", headers=new_headers,
        json={"profile_id": profile_id, "engine_type": "bazi"},
    )
    assert report_again.status_code == 402, report_again.text
    assert report_again.json()["code"] == 402
