"""
Integration, DB Persistence & RBAC tests for Trilingual Customer Notifications,
Channel Preferences, and Communication Dispatch Logs (/api/notifications/...).
"""

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User


@pytest.fixture()
def notif_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_comms_actors():
    cust1 = User(email="notif.c1@fixconnect.test", phone="9666666601", password_hash="x", role="CUSTOMER", status="ACTIVE")
    cust2 = User(email="notif.c2@fixconnect.test", phone="9666666602", password_hash="x", role="CUSTOMER", status="ACTIVE")
    tech = User(email="notif.tech@fixconnect.test", phone="9666666603", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    admin = User(email="notif.admin@fixconnect.test", phone="9666666604", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust1, cust2, tech, admin])
    db.session.commit()
    return cust1.id, cust2.id, tech.id, admin.id


def test_preferences_trilingual_milestone_dispatch_and_read_flow(notif_app):
    with notif_app.app_context():
        c1_uid, c2_uid, tech_uid, _ = _seed_comms_actors()

    client = notif_app.test_client()

    # Unauthenticated rejected
    assert client.get("/api/notifications/preferences").status_code == 401

    # Customer sets Telugu preference and disables SMS_SIM while keeping IN_APP & WHATSAPP_SIM
    upd = client.put(
        "/api/notifications/preferences",
        headers={"X-User-Id": str(c1_uid)},
        json={
            "preferred_language": "te",
            "in_app_enabled": True,
            "sms_sim_enabled": False,
            "whatsapp_sim_enabled": True,
        },
    )
    assert upd.status_code == 200
    assert upd.get_json()["data"]["preferred_language"] == "te"
    assert upd.get_json()["data"]["sms_sim_enabled"] is False

    # Invalid language code rejected
    assert client.put(
        "/api/notifications/preferences",
        headers={"X-User-Id": str(c1_uid)},
        json={"preferred_language": "zz"},
    ).status_code == 400

    # Customer cannot invoke milestone dispatcher endpoint (only ADMIN / TECHNICIAN)
    assert client.post(
        "/api/notifications/dispatch-milestone",
        headers={"X-User-Id": str(c1_uid)},
        json={"user_id": c1_uid, "event_code": "BOOKING_CONFIRMED", "params": {}},
    ).status_code == 403

    # Technician dispatches BOOKING_CONFIRMED milestone -> renders Telugu automatically and honors opt-outs
    disp = client.post(
        "/api/notifications/dispatch-milestone",
        headers={"X-User-Id": str(tech_uid)},
        json={
            "user_id": c1_uid,
            "booking_id": "BK-NTF-100",
            "event_code": "BOOKING_CONFIRMED",
            "params": {"customer_name": "రమేష్", "booking_id": "BK-NTF-100", "appliance": "Split AC"},
        },
    )
    assert disp.status_code == 201
    res_data = disp.get_json()["data"]
    assert res_data["language"] == "te"
    assert "నమస్తే" in res_data["rendered_message"]
    by_channel = {d["channel"]: d["status"] for d in res_data["deliveries"]}
    assert by_channel["IN_APP"] == "DELIVERED"
    assert by_channel["SMS_SIM"] == "SKIPPED_PREFERENCE"
    assert by_channel["WHATSAPP_SIM"] == "DELIVERED"

    # Unread count increments to 1, third-party customer cannot read/mark it
    cnt = client.get("/api/notifications/unread-count", headers={"X-User-Id": str(c1_uid)}).get_json()["data"]["unread_count"]
    assert cnt == 1

    notifs = client.get("/api/notifications", headers={"X-User-Id": str(c1_uid)}).get_json()["data"]
    assert len(notifs) == 1
    nid = notifs[0]["id"]

    # Another customer cannot mark c1's notification read
    assert client.put(f"/api/notifications/{nid}/read", headers={"X-User-Id": str(c2_uid)}).status_code == 404

    assert client.put(f"/api/notifications/{nid}/read", headers={"X-User-Id": str(c1_uid)}).status_code == 200
    cnt_after = client.get("/api/notifications/unread-count", headers={"X-User-Id": str(c1_uid)}).get_json()["data"]["unread_count"]
    assert cnt_after == 0

    # User can view own dispatch logs
    logs = client.get("/api/notifications/dispatch-logs", headers={"X-User-Id": str(c1_uid)}).get_json()["data"]
    assert len(logs) == 3
