"""
API integration and RBAC/IDOR security tests for Support Desk (/api/support/*).
"""

from datetime import datetime, timedelta
import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User
from backend.domains.support_desk.models import SupportTicket


@pytest.fixture()
def support_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_support_users():
    c1 = User(email="sup.c1@fixconnect.test", phone="9700000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    c2 = User(email="sup.c2@fixconnect.test", phone="9700000002", password_hash="x", role="CUSTOMER", status="ACTIVE")
    t1 = User(email="sup.t1@fixconnect.test", phone="9700000003", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    a1 = User(email="sup.a1@fixconnect.test", phone="9700000004", password_hash="x", role="ADMIN", status="ACTIVE")
    a2 = User(email="sup.a2@fixconnect.test", phone="9700000005", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([c1, c2, t1, a1, a2])
    db.session.commit()
    return c1.id, c2.id, t1.id, a1.id, a2.id


def test_support_ticket_full_lifecycle_macros_auto_assign_and_analytics(support_app):
    with support_app.app_context():
        c1_id, _c2_id, _t1_id, a1_id, a2_id = _seed_support_users()

    client = support_app.test_client()

    # Unauthenticated access rejected
    assert client.get("/api/support/tickets/my").status_code == 401

    # Customer creates safety-keyword ticket -> triage elevates queue & priority
    create_resp = client.post(
        "/api/support/tickets",
        headers={"X-User-Id": str(c1_id)},
        json={
            "channel": "WEB_PORTAL",
            "category": "GENERAL",
            "priority": "LOW",
            "booking_id": "BK-9001",
            "subject": "Compressor gas leak and burning smell after repair",
            "description": "Strong smell near balcony unit since morning",
            "attachments": [{"filename": "photo.png", "mime_type": "image/png", "size_bytes": 4096}],
        },
    )
    assert create_resp.status_code == 201
    ticket = create_resp.get_json()["data"]
    tid = ticket["id"]
    assert ticket["category"] == "SAFETY"
    assert ticket["queue_name"] == "SAFETY_DESK"
    assert ticket["priority"] == "URGENT"
    assert ticket["status"] == "OPEN"

    # Admin creates multilingual macro and applies it to ticket
    macro_resp = client.post(
        "/api/support/macros",
        headers={"X-User-Id": str(a1_id)},
        json={
            "macro_code": "SAFETY_DISPATCH_EN",
            "title": "Urgent Safety Escalation",
            "category": "SAFETY",
            "language": "en",
            "template_body": "Hi {{requester_email}}, team notified for {{ticket_number}} ({{booking_id}}).",
        },
    )
    assert macro_resp.status_code == 201
    macro_id = macro_resp.get_json()["data"]["id"]

    # Auto-assign across candidate admins
    assign_resp = client.post(
        f"/api/support/tickets/{tid}/auto-assign",
        headers={"X-User-Id": str(a1_id)},
        json={"candidate_agent_ids": [a1_id, a2_id]},
    )
    assert assign_resp.status_code == 200
    assert assign_resp.get_json()["data"]["assigned_agent_user_id"] in (a1_id, a2_id)

    apply_resp = client.post(
        f"/api/support/tickets/{tid}/apply-macro/{macro_id}",
        headers={"X-User-Id": str(a1_id)},
        json={"is_internal": False},
    )
    assert apply_resp.status_code == 201
    rendered = apply_resp.get_json()["data"]["comment"]["body"]
    assert ticket["ticket_number"] in rendered
    assert "BK-9001" in rendered

    # Admin resolves, customer reopens, admin resolves again, customer submits CSAT
    res1 = client.patch(
        f"/api/support/tickets/{tid}/status",
        headers={"X-User-Id": str(a1_id)},
        json={"status": "RESOLVED", "note": "Safety inspection dispatched"},
    )
    assert res1.status_code == 200
    assert res1.get_json()["data"]["status"] == "RESOLVED"

    reopen_resp = client.post(
        f"/api/support/tickets/{tid}/reopen",
        headers={"X-User-Id": str(c1_id)},
        json={"reason": "Need written safety report copy"},
    )
    assert reopen_resp.status_code == 200
    assert reopen_resp.get_json()["data"]["reopen_count"] == 1

    res2 = client.patch(
        f"/api/support/tickets/{tid}/status",
        headers={"X-User-Id": str(a1_id)},
        json={"status": "CLOSED", "note": "Safety report sent"},
    )
    assert res2.status_code == 200

    csat_resp = client.post(
        f"/api/support/tickets/{tid}/csat",
        headers={"X-User-Id": str(c1_id)},
        json={"score": 5, "feedback": "Handled rapidly"},
    )
    assert csat_resp.status_code == 200
    assert csat_resp.get_json()["data"]["csat_score"] == 5

    overview = client.get("/api/support/analytics/overview", headers={"X-User-Id": str(a1_id)})
    assert overview.status_code == 200
    ov_data = overview.get_json()["data"]
    assert ov_data["total_tickets"] == 1
    assert ov_data["csat_average"] == 5.0


def test_support_desk_rbac_idor_and_internal_notes_isolation(support_app):
    with support_app.app_context():
        c1_id, c2_id, t1_id, a1_id, _a2_id = _seed_support_users()

    client = support_app.test_client()

    t_resp = client.post(
        "/api/support/tickets",
        headers={"X-User-Id": str(c1_id)},
        json={
            "subject": "Billing discrepancy on invoice",
            "description": "Double charged GST amount yesterday",
            "category": "BILLING",
        },
    )
    tid = t_resp.get_json()["data"]["id"]

    # Admin posts an internal agent-only note AND a public reply
    priv_resp = client.post(
        f"/api/support/tickets/{tid}/comments",
        headers={"X-User-Id": str(a1_id)},
        json={"body": "INTERNAL: Check Razorpay settlement log", "is_internal": True},
    )
    assert priv_resp.status_code == 201
    pub_resp = client.post(
        f"/api/support/tickets/{tid}/comments",
        headers={"X-User-Id": str(a1_id)},
        json={"body": "We are reviewing your payment receipt.", "is_internal": False},
    )
    assert pub_resp.status_code == 201

    # Customer 1 sees public reply ONLY — internal note is strictly hidden
    c1_detail = client.get(f"/api/support/tickets/{tid}", headers={"X-User-Id": str(c1_id)})
    assert c1_detail.status_code == 200
    c1_bodies = [c["body"] for c in c1_detail.get_json()["data"]["comments"]]
    assert "We are reviewing your payment receipt." in c1_bodies
    assert all("INTERNAL:" not in b for b in c1_bodies)

    # Admin sees both public and internal notes
    adm_detail = client.get(f"/api/support/tickets/{tid}", headers={"X-User-Id": str(a1_id)})
    assert len(adm_detail.get_json()["data"]["comments"]) == 2

    # Customer 2 IDOR checks -> 403
    assert client.get(f"/api/support/tickets/{tid}", headers={"X-User-Id": str(c2_id)}).status_code == 403
    assert client.post(
        f"/api/support/tickets/{tid}/comments",
        headers={"X-User-Id": str(c2_id)},
        json={"body": "Trying to peek"},
    ).status_code == 403

    # Customer 1 cannot post is_internal=True -> 403
    assert client.post(
        f"/api/support/tickets/{tid}/comments",
        headers={"X-User-Id": str(c1_id)},
        json={"body": "Fake internal", "is_internal": True},
    ).status_code == 403

    # Technician / Customer cannot access admin workbench endpoints -> 403
    assert client.get("/api/support/tickets", headers={"X-User-Id": str(t1_id)}).status_code == 403
    assert client.post("/api/support/macros", headers={"X-User-Id": str(c1_id)}, json={}).status_code == 403
    assert client.post("/api/support/jobs/check-sla-breaches", headers={"X-User-Id": str(c1_id)}).status_code == 403

    # Simulate SLA expiry and verify breach sweep marks ticket
    with support_app.app_context():
        row = db.session.get(SupportTicket, tid)
        row.first_response_due_at = datetime.utcnow() - timedelta(hours=3)
        row.first_responded_at = None
        db.session.commit()

    sweep = client.post("/api/support/jobs/check-sla-breaches", headers={"X-User-Id": str(a1_id)})
    assert sweep.status_code == 200
    assert tid in sweep.get_json()["data"]["breached_ticket_ids"]
