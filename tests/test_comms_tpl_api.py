"""
API integration & RBAC tests for Communications Templates (/api/comms-templates/*).
"""

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User
import backend.domains.comms_templates.models  # noqa: F401
from backend.domains.comms_templates.routes import comms_templates_bp


@pytest.fixture()
def comms_app():
    app = create_app("testing")
    if "comms_templates" not in app.blueprints:
        app.register_blueprint(comms_templates_bp)

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_users():
    cust = User(email="cmt.cust@fixconnect.test", phone="9080000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    tech = User(email="cmt.tech@fixconnect.test", phone="9080000002", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    adm = User(email="cmt.adm@fixconnect.test", phone="9080000003", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust, tech, adm])
    db.session.commit()
    return cust.id, tech.id, adm.id


def test_rbac_blocks_non_admins(comms_app):
    with comms_app.app_context():
        cust_id, tech_id, _ = _seed_users()

    client = comms_app.test_client()

    assert client.get("/api/comms-templates").status_code == 401
    assert client.get("/api/comms-templates", headers={"X-User-Id": str(cust_id)}).status_code == 403
    assert client.get("/api/comms-templates", headers={"X-User-Id": str(tech_id)}).status_code == 403
    assert client.post("/api/comms-templates", headers={"X-User-Id": str(cust_id)}, json={}).status_code == 403


def test_sms_dlt_lifecycle_ab_dispatch_and_analytics(comms_app):
    with comms_app.app_context():
        _, _, adm_id = _seed_users()

    client = comms_app.test_client()
    adm_hdr = {"X-User-Id": str(adm_id)}

    # 1. SMS without 19-digit DLT ID fails
    bad_sms = client.post(
        "/api/comms-templates",
        headers=adm_hdr,
        json={
            "template_code": "BOOKING_CONF_SMS",
            "name": "Booking Confirmation SMS",
            "channel": "SMS",
            "event_trigger": "BOOKING_CONFIRMED",
            "dlt_template_id": "12345",
            "required_vars": ["customer_name", "booking_code", "otp"],
        },
    )
    assert bad_sms.status_code == 400

    # 2. Create valid SMS template
    ok_sms = client.post(
        "/api/comms-templates",
        headers=adm_hdr,
        json={
            "template_code": "BOOKING_CONF_SMS",
            "name": "Booking Confirmation SMS",
            "channel": "SMS",
            "event_trigger": "BOOKING_CONFIRMED",
            "dlt_template_id": "1107161234567890123",
            "required_vars": ["customer_name", "booking_code", "otp"],
        },
    )
    assert ok_sms.status_code == 201
    tpl_id = ok_sms.get_json()["data"]["id"]
    assert ok_sms.get_json()["data"]["status"] == "DRAFT"

    # Duplicate template_code rejected
    dup = client.post(
        "/api/comms-templates",
        headers=adm_hdr,
        json={
            "template_code": "BOOKING_CONF_SMS",
            "name": "Dup SMS",
            "channel": "SMS",
            "event_trigger": "BOOKING_CONFIRMED",
            "dlt_template_id": "1107161234567890123",
        },
    )
    assert dup.status_code == 409

    # Cannot approve before publishing at least one variant
    early_approve = client.post(f"/api/comms-templates/{tpl_id}/approve", headers=adm_hdr)
    assert early_approve.status_code == 400

    # 3. Publish CONTROL_A and VARIANT_B in English + Hindi variant
    v_a = client.post(
        f"/api/comms-templates/{tpl_id}/variants",
        headers=adm_hdr,
        json={
            "language": "en",
            "variant_label": "CONTROL_A",
            "traffic_weight_pct": 60,
            "body_text": "Hi {{customer_name}}, FixConnect booking {{booking_code}} confirmed. OTP: {{otp}}.",
        },
    )
    assert v_a.status_code == 201

    v_b = client.post(
        f"/api/comms-templates/{tpl_id}/variants",
        headers=adm_hdr,
        json={
            "language": "en",
            "variant_label": "VARIANT_B",
            "traffic_weight_pct": 40,
            "body_text": "FixConnect: {{customer_name}}, your repair {{booking_code}} is booked! Share OTP {{otp}}.",
        },
    )
    assert v_b.status_code == 201

    v_hi = client.post(
        f"/api/comms-templates/{tpl_id}/variants",
        headers=adm_hdr,
        json={
            "language": "hi",
            "variant_label": "CONTROL_A",
            "traffic_weight_pct": 100,
            "body_text": "नमस्ते {{customer_name}}, बुकिंग {{booking_code}} पक्की है। OTP: {{otp}}",
        },
    )
    assert v_hi.status_code == 201

    # 4. Dry-run preview works on DRAFT and creates RENDERED audit log
    bad_preview = client.post(
        f"/api/comms-templates/{tpl_id}/render-preview",
        headers=adm_hdr,
        json={"language": "en", "variables": {"customer_name": "Kiran"}},
    )
    assert bad_preview.status_code == 400

    preview = client.post(
        f"/api/comms-templates/{tpl_id}/render-preview",
        headers=adm_hdr,
        json={
            "language": "en",
            "recipient": "+919876543210",
            "dispatch_seed": "bk-101",
            "variables": {"customer_name": "Kiran", "booking_code": "FC-101", "otp": "4422"},
        },
    )
    assert preview.status_code == 200
    pv_data = preview.get_json()["data"]
    assert pv_data["audit_log"]["delivery_status"] == "RENDERED"
    assert pv_data["audit_log"]["recipient_masked"] == "********3210"
    assert pv_data["sms_metrics"]["segment_count"] == 1

    # 5. Dispatch blocked while template is DRAFT
    draft_dispatch = client.post(
        f"/api/comms-templates/{tpl_id}/simulate-dispatch",
        headers=adm_hdr,
        json={
            "language": "en",
            "recipient": "+919876543210",
            "variables": {"customer_name": "Kiran", "booking_code": "FC-101", "otp": "4422"},
        },
    )
    assert draft_dispatch.status_code == 409

    # 6. Approve template and simulate A/B dispatches
    app_resp = client.post(f"/api/comms-templates/{tpl_id}/approve", headers=adm_hdr)
    assert app_resp.status_code == 200
    assert app_resp.get_json()["data"]["status"] == "APPROVED"

    # Reject clicked=True on BOUNCED
    bad_sim = client.post(
        f"/api/comms-templates/{tpl_id}/simulate-dispatch",
        headers=adm_hdr,
        json={
            "language": "en",
            "recipient": "+919876543210",
            "simulate_outcome": "BOUNCED",
            "clicked": True,
            "variables": {"customer_name": "Kiran", "booking_code": "FC-101", "otp": "4422"},
        },
    )
    assert bad_sim.status_code == 400

    # Pinned CONTROL_A: 2 delivered (1 clicked)
    for clicked in (True, False):
        r = client.post(
            f"/api/comms-templates/{tpl_id}/simulate-dispatch",
            headers=adm_hdr,
            json={
                "language": "en",
                "variant_label": "CONTROL_A",
                "recipient": "+919811112222",
                "simulate_outcome": "DELIVERED",
                "clicked": clicked,
                "variables": {"customer_name": "Asha", "booking_code": "FC-102", "otp": "9911"},
            },
        )
        assert r.status_code == 201

    # Pinned VARIANT_B: 1 delivered + clicked, 1 bounced
    r_b1 = client.post(
        f"/api/comms-templates/{tpl_id}/simulate-dispatch",
        headers=adm_hdr,
        json={
            "language": "en",
            "variant_label": "VARIANT_B",
            "recipient": "+919833334444",
            "simulate_outcome": "DELIVERED",
            "clicked": True,
            "variables": {"customer_name": "Dev", "booking_code": "FC-103", "otp": "7733"},
        },
    )
    assert r_b1.status_code == 201

    r_b2 = client.post(
        f"/api/comms-templates/{tpl_id}/simulate-dispatch",
        headers=adm_hdr,
        json={
            "language": "en",
            "variant_label": "VARIANT_B",
            "recipient": "+919855556666",
            "simulate_outcome": "BOUNCED",
            "variables": {"customer_name": "Dev", "booking_code": "FC-104", "otp": "7744"},
        },
    )
    assert r_b2.status_code == 201

    # 7. Check template analytics & global overview
    ana = client.get(f"/api/comms-templates/{tpl_id}/analytics", headers=adm_hdr)
    assert ana.status_code == 200
    ana_data = ana.get_json()["data"]
    assert ana_data["totals"]["sent_count"] == 4
    assert ana_data["totals"]["delivered_count"] == 3
    assert ana_data["totals"]["clicked_count"] == 2
    assert ana_data["totals"]["delivery_rate_pct"] == 75.0
    assert ana_data["audit_status_breakdown"]["RENDERED"] == 1
    assert ana_data["audit_status_breakdown"]["DELIVERED"] == 3
    assert ana_data["audit_status_breakdown"]["BOUNCED"] == 1

    overview = client.get("/api/comms-templates/analytics/overview", headers=adm_hdr)
    assert overview.status_code == 200
    assert overview.get_json()["data"]["approved_templates"] == 1

    # 8. Version bump reverts APPROVED -> DRAFT & deactivates older variant for same slot
    v2 = client.post(
        f"/api/comms-templates/{tpl_id}/variants",
        headers=adm_hdr,
        json={
            "language": "en",
            "variant_label": "CONTROL_A",
            "traffic_weight_pct": 100,
            "bump_version": True,
            "body_text": "Hi {{customer_name}}, booking {{booking_code}} v2 OTP {{otp}}.",
        },
    )
    assert v2.status_code == 201
    v2_data = v2.get_json()["data"]
    assert v2_data["variant"]["version_num"] == 2
    assert v2_data["template"]["status"] == "DRAFT"

    # 9. Audit logs filtering
    logs_resp = client.get(
        f"/api/comms-templates/audit-logs?template_id={tpl_id}&delivery_status=BOUNCED",
        headers=adm_hdr,
    )
    assert logs_resp.status_code == 200
    assert logs_resp.get_json()["data"]["count"] == 1

    # 10. Archive blocks further mutations
    arch = client.post(f"/api/comms-templates/{tpl_id}/archive", headers=adm_hdr)
    assert arch.status_code == 200
    assert arch.get_json()["data"]["status"] == "ARCHIVED"
    assert client.put(f"/api/comms-templates/{tpl_id}", headers=adm_hdr, json={"name": "Nope"}).status_code == 409


def test_email_html_escaping_and_subject_requirement(comms_app):
    with comms_app.app_context():
        _, _, adm_id = _seed_users()

    client = comms_app.test_client()
    adm_hdr = {"X-User-Id": str(adm_id)}

    email_tpl = client.post(
        "/api/comms-templates",
        headers=adm_hdr,
        json={
            "template_code": "INVOICE_READY_EMAIL",
            "name": "Invoice Ready Email",
            "channel": "EMAIL",
            "event_trigger": "INVOICE_READY",
            "required_vars": ["customer_name", "invoice_no"],
        },
    )
    assert email_tpl.status_code == 201
    tpl_id = email_tpl.get_json()["data"]["id"]

    # EMAIL variant without subject_line rejected
    no_subj = client.post(
        f"/api/comms-templates/{tpl_id}/variants",
        headers=adm_hdr,
        json={
            "language": "en",
            "variant_label": "CONTROL_A",
            "body_text": "<p>Hello {{customer_name}}, invoice {{invoice_no}} is ready.</p>",
        },
    )
    assert no_subj.status_code == 400

    with_subj = client.post(
        f"/api/comms-templates/{tpl_id}/variants",
        headers=adm_hdr,
        json={
            "language": "en",
            "variant_label": "CONTROL_A",
            "subject_line": "Invoice {{invoice_no}} Ready",
            "body_text": "<p>Hello {{customer_name}}, invoice {{invoice_no}} is ready.</p>",
        },
    )
    assert with_subj.status_code == 201

    preview = client.post(
        f"/api/comms-templates/{tpl_id}/render-preview",
        headers=adm_hdr,
        json={
            "language": "en",
            "recipient": "customer@fixconnect.in",
            "variables": {"customer_name": "<b>Sita</b>", "invoice_no": "INV-2026-88"},
        },
    )
    assert preview.status_code == 200
    pv = preview.get_json()["data"]
    assert "&lt;b&gt;Sita&lt;/b&gt;" in pv["rendered_body"]
    assert pv["rendered_subject"] == "Invoice INV-2026-88 Ready"
    assert pv["audit_log"]["recipient_masked"] == "cu***@fixconnect.in"
