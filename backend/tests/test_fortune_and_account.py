"""运势规则化输出与账户隐私接口。"""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from backend.api.main import app


client = TestClient(app)
PREFIX = "/api/v1"


def _guest() -> dict[str, str]:
    res = client.post(f"{PREFIX}/auth/guest")
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _profile(headers: dict[str, str]) -> str:
    res = client.post(
        f"{PREFIX}/profiles", headers=headers,
        json={"display_name": "运势测试", "gender": "male",
              "birth_data": {"birth_date": "1992-08-14", "birth_time": "09:30",
                             "time_accuracy": "exact", "timezone": "Asia/Shanghai"}},
    )
    assert res.status_code == 201, res.text
    return res.json()["data"]["id"]


def _calc(engine: str, profile_id: str, headers: dict[str, str]) -> None:
    res = client.post(f"{PREFIX}/calc/{engine}", headers=headers,
                      json={"profile_id": profile_id, "school": "zhongzhou", "house_system": "porphyry"})
    assert res.status_code == 200, (engine, res.text)


def test_fortune_returns_structured_facts_and_guidance():
    headers = _guest()
    profile_id = _profile(headers)
    for engine in ("bazi", "ziwei", "astrology"):
        _calc(engine, profile_id, headers)
        res = client.get(f"{PREFIX}/fortune/daily", headers=headers,
                         params={"profile_id": profile_id, "engine": engine})
        assert res.status_code == 200, (engine, res.text)
        data = res.json()["data"]
        assert data["headline"], engine
        assert data["facts"], engine
        assert all(f["label"] and f["value"] for f in data["facts"]), engine
        assert data["guidance"], engine
        assert all(g["title"] and g["body"] for g in data["guidance"]), engine


def test_fortune_current_dayun_matches_target_year():
    headers = _guest()
    profile_id = _profile(headers)
    _calc("bazi", profile_id, headers)
    res = client.get(f"{PREFIX}/fortune/daily", headers=headers,
                     params={"profile_id": profile_id, "engine": "bazi"})
    facts = {f["label"]: f["value"] for f in res.json()["data"]["facts"]}
    dayun = facts["当前大运"]
    chart = client.get(f"{PREFIX}/profiles/{profile_id}/charts", headers=headers).json()["data"]["bazi"][0]
    assert chart["id"]
    from backend.core.database import SessionLocal
    from backend.models import BaziChart
    with SessionLocal() as db:
        row = db.get(BaziChart, uuid.UUID(chart["id"]))
        cycles = row.luck_cycles["da_yun"]
    matched = [d for d in cycles if f"{d['start_year']}–{d['end_year']}" in dayun]
    assert matched, dayun
    assert matched[0]["start_year"] <= 2026 <= matched[0]["end_year"]


def test_fortune_period_guard():
    """日运、月运、年运都是规则化事实，游客免费可用；只拦截非法周期。"""
    headers = _guest()
    profile_id = _profile(headers)
    _calc("bazi", profile_id, headers)
    bad = client.get(f"{PREFIX}/fortune/weekly", headers=headers, params={"profile_id": profile_id})
    assert bad.status_code == 400
    for period in ("daily", "monthly", "yearly"):
        res = client.get(f"{PREFIX}/fortune/{period}", headers=headers, params={"profile_id": profile_id})
        assert res.status_code == 200, (period, res.text)
        assert res.json()["data"]["period"] == period
        assert res.json()["data"]["facts"]


def test_relationship_calculation_is_free_for_guests():
    """合盘计算属于事实层，游客可用；合盘报告仍需付费。"""
    headers = _guest()
    self_id = _profile(headers)
    partner = client.post(
        f"{PREFIX}/profiles", headers=headers,
        json={"display_name": "对方", "gender": "female", "birth_data": {
            "birth_date": "1994-03-02", "birth_time": "14:00",
            "time_accuracy": "exact", "timezone": "Asia/Shanghai"}},
    )
    assert partner.status_code == 201, partner.text
    partner_id = partner.json().get("id") or partner.json()["data"]["id"]

    res = client.post(
        f"{PREFIX}/relationships", headers=headers,
        json={"title": "合盘测试", "relation_type": "love", "engine_type": "bazi",
              "self_profile_id": self_id, "partner_profile_id": partner_id,
              "partner_consent_granted": True},
    )
    assert res.status_code == 201, res.text
    assert client.get(f"{PREFIX}/relationships", headers=headers).status_code == 200


def test_agent_session_list_route_is_not_shadowed():
    headers = _guest()
    res = client.get(f"{PREFIX}/agents/sessions", headers=headers)
    assert res.status_code == 403, res.text
    assert res.json()["code"] == 4011


def test_account_endpoints_require_registration():
    headers = _guest()
    for method, path in (("GET", "/account/settings"), ("GET", "/account/export"), ("POST", "/account/delete")):
        res = client.request(method, f"{PREFIX}{path}", headers=headers)
        assert res.status_code == 403, (path, res.text)


def test_account_settings_export_and_delete():
    guest_token_res = client.post(f"{PREFIX}/auth/guest")
    guest_token = guest_token_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {guest_token}"}
    profile_id = _profile(headers)
    _calc("bazi", profile_id, headers)
    client.post(f"{PREFIX}/calc/tarot", headers=headers,
                json={"spread_code": "three", "question": "", "topic": "general"})

    email = f"privacy_{uuid.uuid4().hex[:8]}@zhiming.cn"
    reg = client.post(f"{PREFIX}/auth/register", json={
        "email": email, "password": "Qa@123456", "nickname": "隐私测试",
        "accept_privacy_policy": True, "guest_token": guest_token,
    })
    assert reg.status_code == 200, reg.text
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    settings = client.get(f"{PREFIX}/account/settings", headers=headers)
    assert settings.status_code == 200
    assert settings.json()["data"]["default_zi_day_rule"] == "zi_chu"

    updated = client.put(f"{PREFIX}/account/settings", headers=headers,
                         json={"default_zi_day_rule": "zi_zheng", "default_true_solar_time": True})
    assert updated.status_code == 200
    assert updated.json()["data"]["default_zi_day_rule"] == "zi_zheng"
    assert updated.json()["data"]["default_true_solar_time"] is True

    export = client.get(f"{PREFIX}/account/export", headers=headers)
    assert export.status_code == 200, export.text
    data = export.json()["data"]
    assert data["user"]["email"] == email
    assert len(data["profiles"]) == 1
    assert data["profiles"][0]["birth_data"]["birth_date"] == "1992-08-14"
    assert len(data["charts"]["bazi"]) == 1
    assert len(data["tarot_records"]) == 1

    deleted = client.post(f"{PREFIX}/account/delete", headers=headers)
    assert deleted.status_code == 200, deleted.text
    login = client.post(f"{PREFIX}/auth/login", json={"email": email, "password": "Qa@123456"})
    assert login.status_code == 401
    me = client.get(f"{PREFIX}/auth/me", headers=headers)
    assert me.status_code == 401
