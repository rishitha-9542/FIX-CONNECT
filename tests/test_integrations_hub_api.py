"""
API integration & RBAC tests for Integrations Hub (/api/integrations-hub/*).
"""

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User


@pytest.fixture()
def hub_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_hub_users():
    cust = User(email="hub.cust@fixconnect.test", phone="9040000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    adm = User(email="hub.adm@fixconnect.test", phone="9040000002", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust, adm])
    db.session.commit()
    return cust.id, adm.id


def test_partner_keys_webhooks_dlq_replay_and_erp_sync(hub_app):
    with hub_app.app_context():
        cust_id, adm_id = _seed_hub_users()

    client = hub_app.test_client()

    # Non-admin blocked
    assert client.get("/api/integrations-hub/clients", headers={"X-User-Id": str(cust_id)}).status_code == 403

    # Create partner client -> one-time key returned
    c_resp = client.post(
        "/api/integrations-hub/clients",
        headers={"X-User-Id": str(adm_id)},
        json={
            "partner_name": "LG Care Warranty API",
            "partner_type": "OEM_WARRANTY",
            "scopes": ["bookings:read", "webhooks:manage"],
            "rate_limit_per_min": 500,
        },
    )
    assert c_resp.status_code == 201
    c_data = c_resp.get_json()["data"]
    client_id = c_data["id"]
    first_key = c_data["api_key_once"]
    assert first_key.startswith(c_data["key_prefix"])

    # Rotate key -> yields different key
    rot_resp = client.post(f"/api/integrations-hub/clients/{client_id}/rotate-key", headers={"X-User-Id": str(adm_id)})
    assert rot_resp.status_code == 200
    assert rot_resp.get_json()["data"]["api_key_once"] != first_key

    # Register webhook endpoint (reject SSRF)
    bad_wh = client.post(
        "/api/integrations-hub/webhooks",
        headers={"X-User-Id": str(adm_id)},
        json={"client_id": client_id, "target_url": "https://127.0.0.1/hook", "subscribed_events": ["INVOICE_ISSUED"]},
    )
    assert bad_wh.status_code == 400

    wh_resp = client.post(
        "/api/integrations-hub/webhooks",
        headers={"X-User-Id": str(adm_id)},
        json={
            "client_id": client_id,
            "target_url": "https://webhooks.lgservice.in/fixconnect",
            "subscribed_events": ["INVOICE_ISSUED", "RMA_APPROVED"],
            "max_retries": 2,
        },
    )
    assert wh_resp.status_code == 201
    ep_id = wh_resp.get_json()["data"]["id"]

    # Simulated 503 failure -> enters RETRYING; replay with force_success=False -> DLQ; replay force_success=True -> DELIVERED
    fail_dlv = client.post(
        f"/api/integrations-hub/webhooks/{ep_id}/dispatch",
        headers={"X-User-Id": str(adm_id)},
        json={"event_type": "INVOICE_ISSUED", "idempotency_key": "IDEM-1001", "payload": {"inv": "INV-1"}, "simulated_http_status": 503},
    )
    assert fail_dlv.status_code == 201
    dlv_id = fail_dlv.get_json()["data"]["id"]
    assert fail_dlv.get_json()["data"]["status"] == "RETRYING"

    # Duplicate idempotency_key rejected
    dup_dlv = client.post(
        f"/api/integrations-hub/webhooks/{ep_id}/dispatch",
        headers={"X-User-Id": str(adm_id)},
        json={"event_type": "INVOICE_ISSUED", "idempotency_key": "IDEM-1001", "payload": {}},
    )
    assert dup_dlv.status_code == 409

    # Retry exhausts max_retries=2 -> DLQ
    dlq_resp = client.post(
        f"/api/integrations-hub/deliveries/{dlv_id}/retry",
        headers={"X-User-Id": str(adm_id)},
        json={"force_success": False},
    )
    assert dlq_resp.status_code == 200
    assert dlq_resp.get_json()["data"]["status"] == "DLQ"

    # Replay from DLQ succeeds
    replay_ok = client.post(
        f"/api/integrations-hub/deliveries/{dlv_id}/retry",
        headers={"X-User-Id": str(adm_id)},
        json={"force_success": True},
    )
    assert replay_ok.status_code == 200
    assert replay_ok.get_json()["data"]["status"] == "DELIVERED"

    # ERP Sync (Tally XML + Acknowledge)
    erp_resp = client.post(
        "/api/integrations-hub/erp-sync",
        headers={"X-User-Id": str(adm_id)},
        json={
            "erp_target": "TALLY_PRIME",
            "entity_type": "INVOICE",
            "entity_id": "INV-2026-500",
            "party_name": "Vijayawada Mall Mgmt",
            "taxable_amount": 10000,
            "cgst_amount": 900,
            "sgst_amount": 900,
        },
    )
    assert erp_resp.status_code == 201
    erp_id = erp_resp.get_json()["data"]["id"]
    assert "<VOUCHERNUMBER>INV-2026-500</VOUCHERNUMBER>" in erp_resp.get_json()["data"]["formatted_payload"]

    ack = client.post(
        f"/api/integrations-hub/erp-sync/{erp_id}/acknowledge",
        headers={"X-User-Id": str(adm_id)},
        json={"external_doc_id": "TALLY-VCH-8812"},
    )
    assert ack.status_code == 200
    assert ack.get_json()["data"]["status"] == "ACKNOWLEDGED"
