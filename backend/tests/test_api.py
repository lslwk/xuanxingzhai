"""API 冒烟测试：注册 → 档案 → 计算 → 报告 → 商业闭环。"""

from __future__ import annotations

import time
import uuid

from fastapi.testclient import TestClient

from backend.api.main import app

client = TestClient(app)


def _auth() -> dict[str, str]:
    email = f"test_{uuid.uuid4().hex[:10]}@example.com"
    password = "Test@12345"
    r = client.post("/api/v1/auth/register", json={
        "email": email, "password": password, "accept_privacy_policy": True,
    })
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _profile(headers: dict[str, str]) -> str:
    r = client.post("/api/v1/profiles", headers=headers, json={
        "display_name": "测试档案",
        "gender": "male",
        "birth_data": {
            "birth_date": "1990-05-20", "birth_time": "12:00",
            "longitude": 121.47, "latitude": 31.23,
        },
    })
    assert r.status_code == 201, r.text
    return r.json()["data"]["id"]


def test_health_and_public_endpoints() -> None:
    assert client.get("/api/v1/health").json()["data"]["status"] == "ok"
    assert len(client.get("/api/v1/public/engines").json()["data"]) == 4
    assert client.get("/api/v1/public/home").json()["data"]["engines"]


def test_auth_and_profile_crud() -> None:
    headers = _auth()
    assert client.get("/api/v1/auth/me", headers=headers).json()["email"]
    profile_id = _profile(headers)
    r = client.get(f"/api/v1/profiles/{profile_id}", headers=headers)
    assert r.json()["data"]["birth_data"]["birth_date"] == "1990-05-20"
    assert len(client.get("/api/v1/profiles", headers=headers).json()["data"]) >= 1


def test_all_four_engines() -> None:
    headers = _auth()
    profile_id = _profile(headers)
    for engine in ("bazi", "ziwei", "astrology"):
        r = client.post(f"/api/v1/calc/{engine}", headers=headers, json={"profile_id": profile_id})
        assert r.status_code == 200, r.text
        data = r.json()["data"]
        assert data["rule_version"]
        assert data["validation_issues"] == []
    r = client.post("/api/v1/calc/tarot", headers=headers, json={
        "spread_code": "three", "question": "近期工作如何安排",
    })
    assert r.status_code == 200, r.text
    assert len(r.json()["data"]["result"]["draws"]) == 3


def _buy_report_entitlement(headers: dict[str, str]) -> None:
    """走完下单与支付回调，拿到一次报告权益。"""
    products = client.get("/api/v1/commerce/products").json()["data"]
    product = next(p for p in products if p["code"] == "bazi_deep_report")
    order = client.post("/api/v1/commerce/orders", headers=headers, json={
        "product_code": product["code"], "idempotency_key": f"test-{uuid.uuid4().hex}",
    })
    assert order.status_code in (200, 201), order.text
    order_id = order.json()["data"]["id"]
    payment = client.post("/api/v1/commerce/payments", headers=headers, json={"order_id": order_id})
    assert payment.status_code in (200, 201), payment.text
    payment_no = payment.json()["data"]["payment_no"]
    callback = client.post("/api/v1/commerce/payments/mock/callback", json={
        "payment_no": payment_no, "status": "succeeded",
        "transaction_id": f"txn-{uuid.uuid4().hex[:8]}",
    })
    assert callback.status_code == 200, callback.text
    assert callback.json()["data"]["status"] == "succeeded"


def test_report_pipeline() -> None:
    headers = _auth()
    profile_id = _profile(headers)
    client.post("/api/v1/calc/bazi", headers=headers, json={"profile_id": profile_id})

    blocked = client.post("/api/v1/reports", headers=headers, json={
        "profile_id": profile_id, "engine_type": "bazi",
    })
    assert blocked.status_code == 402, blocked.text

    _buy_report_entitlement(headers)
    r = client.post("/api/v1/reports", headers=headers, json={
        "profile_id": profile_id, "engine_type": "bazi",
    })
    assert r.status_code == 202, r.text
    ids = r.json()["data"]
    for _ in range(20):
        task = client.get(f"/api/v1/reports/tasks/{ids['task_id']}", headers=headers).json()
        if task["status"] in ("succeeded", "failed"):
            break
        time.sleep(0.2)
    assert task["status"] == "succeeded"
    report = client.get(f"/api/v1/reports/{ids['report_id']}", headers=headers).json()["data"]
    assert report["status"] == "ready"
    content = report["content_json"]
    topics = content["topics"]
    assert len(topics) >= 8
    assert {t["category"] for t in topics} >= {"格局", "身强弱", "喜忌", "大运"}
    body = content["sections"][0]["body"]
    assert "逐条议题解读" in body
    for topic in topics:
        assert topic["title"] in body

    spent = client.post("/api/v1/reports", headers=headers, json={
        "profile_id": profile_id, "engine_type": "bazi",
    })
    assert spent.status_code == 402, spent.text


def test_tarot_history_persisted() -> None:
    headers = _auth()
    r = client.post("/api/v1/calc/tarot", headers=headers, json={
        "spread_code": "single", "question": "今天需要注意什么",
    })
    record_id = r.json()["data"]["record_id"]
    detail = client.get(f"/api/v1/calc/tarot/history/{record_id}", headers=headers).json()["data"]
    assert len(detail["draws"]) == 1
    assert detail["draws"][0]["keywords"]
    assert detail["draws"][0]["position_meaning"]
    history = client.get("/api/v1/calc/tarot/history", headers=headers).json()["data"]
    assert history[0]["spread_name"]


def test_chart_detail_matches_calculation() -> None:
    headers = _auth()
    profile_id = _profile(headers)
    for engine in ("bazi", "ziwei", "astrology"):
        calc = client.post(
            f"/api/v1/calc/{engine}", headers=headers, json={"profile_id": profile_id}
        ).json()["data"]
        detail = client.get(f"/api/v1/calc/charts/{engine}/{calc['chart_id']}", headers=headers)
        assert detail.status_code == 200, detail.text
        data = detail.json()["data"]
        assert data["rule_version"] == calc["rule_version"]
        assert data["profile"]["id"] == profile_id
        if engine == "bazi":
            assert data["result"]["pillars"]["day"]["gan_zhi"] == calc["result"]["pillars"]["day"]["gan_zhi"]
            assert data["result"]["lunar"]["zodiac"]
        elif engine == "ziwei":
            assert len(data["result"]["palaces"]) == 12
            assert data["result"]["palaces"][0]["majorStars"] is not None
        else:
            assert len(data["result"]["houses"]) == 12
            assert data["result"]["aspects"][0]["aspect_name"]

    charts = client.get(f"/api/v1/profiles/{profile_id}/charts", headers=headers).json()["data"]
    assert charts["bazi"][0]["summary"]
    assert charts["ziwei"][0]["summary"]
    assert charts["astrology"][0]["summary"]


def test_chart_detail_rejects_other_users() -> None:
    owner = _auth()
    profile_id = _profile(owner)
    chart_id = client.post(
        "/api/v1/calc/bazi", headers=owner, json={"profile_id": profile_id}
    ).json()["data"]["chart_id"]
    other = _auth()
    assert client.get(f"/api/v1/calc/charts/bazi/{chart_id}", headers=other).status_code == 404


def test_payment_idempotency() -> None:
    headers = _auth()
    r = client.post("/api/v1/commerce/orders", headers=headers, json={"product_code": "ai_credit_pack"})
    assert r.status_code == 201, r.text
    order = r.json()["data"]
    p = client.post("/api/v1/commerce/payments", headers=headers, json={"order_id": order["id"]}).json()["data"]
    callback = {"payment_no": p["payment_no"], "status": "succeeded"}
    first = client.post("/api/v1/commerce/payments/mock/callback", json=callback)
    second = client.post("/api/v1/commerce/payments/mock/callback", json=callback)
    assert first.json()["data"]["status"] == "succeeded"
    assert second.json()["data"]["idempotent"] is True
    assert client.get("/api/v1/commerce/orders", headers=headers).json()["data"][0]["status"] == "paid"


def test_admin_requires_privilege() -> None:
    headers = _auth()
    assert client.get("/api/v1/admin/overview", headers=headers).status_code == 403
