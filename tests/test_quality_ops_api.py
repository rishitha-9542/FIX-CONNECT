"""
API integration, repeat-defect automatic quality hold & reinstatement gate,
and RBAC tests for /api/qa/*.
"""

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import Technician, User


@pytest.fixture()
def qa_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_qa_actors():
    cust = User(email="qa.cust@fixconnect.test", phone="9200000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    tech_u = User(email="qa.tech@fixconnect.test", phone="9200000002", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    adm = User(email="qa.adm@fixconnect.test", phone="9200000003", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust, tech_u, adm])
    db.session.flush()
    tech = Technician(
        user_id=tech_u.id,
        name="QA Audit Tech",
        experience_years=4,
        base_area="Benz Circle",
        city="Vijayawada",
        latitude=16.51,
        longitude=80.64,
        is_verified=True,
    )
    db.session.add(tech)
    db.session.commit()
    return cust.id, tech_u.id, tech.id, adm.id


def test_qa_inspection_capa_repeat_defect_hold_and_reinstatement_gate(qa_app):
    with qa_app.app_context():
        _cust_id, _tech_uid, tech_id, adm_id = _seed_qa_actors()

    client = qa_app.test_client()

    # Custom template creation
    tpl = client.post(
        "/api/qa/templates",
        headers={"X-User-Id": str(adm_id)},
        json={
            "template_code": "AC-STRICT-2026",
            "device_category": "AIR_CONDITIONER",
            "title": "Inverter Split AC Strict Audit",
            "checklist_items": [
                {"item_id": "T1", "desc": "Vacuum pump micron gauge < 500", "mandatory": True},
                {"item_id": "T2", "desc": "Flare torque wrench calibration pass", "mandatory": True},
            ],
        },
    )
    assert tpl.status_code == 201
    tpl_id = tpl.get_json()["data"]["id"]

    # Fail #1 -> creates CAPA #1, no hold yet
    run1 = client.post(
        "/api/qa/runs",
        headers={"X-User-Id": str(adm_id)},
        json={
            "booking_id": "BK-QA-1",
            "technician_id": tech_id,
            "device_category": "AIR_CONDITIONER",
            "template_id": tpl_id,
            "checklist_responses": {"T1": False, "T2": True},
        },
    )
    assert run1.status_code == 201
    r1_data = run1.get_json()["data"]
    assert r1_data["audit_run"]["passed"] is False
    assert r1_data["capa_created"] is not None
    assert r1_data["quality_hold_triggered"] is None
    capa1_id = r1_data["capa_created"]["id"]

    # Risk-weighted sampler now marks this technician 100% due to recent failure
    samp = client.post(
        "/api/qa/sampling/check",
        headers={"X-User-Id": str(adm_id)},
        json={"booking_id": "BK-QA-2", "technician_id": tech_id, "job_amount": 499},
    )
    assert samp.status_code == 200
    assert samp.get_json()["data"]["selected"] is True
    assert samp.get_json()["data"]["reason"] == "TECH_REWORK_MONITORING"

    # Fail #2 (failed telemetry Delta-T = 4.0) -> creates CAPA #2 AND triggers TechnicianQualityHold!
    run2 = client.post(
        "/api/qa/runs",
        headers={"X-User-Id": str(adm_id)},
        json={
            "booking_id": "BK-QA-2",
            "technician_id": tech_id,
            "device_category": "AIR_CONDITIONER",
            "checklist_responses": {f"AC_Q{i}": True for i in range(1, 6)},
            "telemetry_metrics": {"delta_t_c": 4.0},
        },
    )
    assert run2.status_code == 201
    r2_data = run2.get_json()["data"]
    assert r2_data["capa_created"] is not None
    assert r2_data["quality_hold_triggered"] is not None
    hold_id = r2_data["quality_hold_triggered"]["id"]
    capa2_id = r2_data["capa_created"]["id"]

    # Reinstatement blocked while CAPAs are open -> 409
    blocked_re = client.post(
        f"/api/qa/holds/{hold_id}/reinstate",
        headers={"X-User-Id": str(adm_id)},
        json={"reinstatement_notes": "Attempt early release"},
    )
    assert blocked_re.status_code == 409

    # Close both CAPAs cleanly through workflow transitions
    for cid in (capa1_id, capa2_id):
        assert client.post(
            f"/api/qa/capa/{cid}/transition",
            headers={"X-User-Id": str(adm_id)},
            json={"status": "ROOT_CAUSE_ASSIGNED", "root_cause_category": "UNDERCHARGED_REFRIGERANT"},
        ).status_code == 200
        assert client.post(
            f"/api/qa/capa/{cid}/transition",
            headers={"X-User-Id": str(adm_id)},
            json={"status": "REWORK_IN_PROGRESS", "corrective_action": "Re-vacuumed and weighed R32 charge"},
        ).status_code == 200
        assert client.post(
            f"/api/qa/capa/{cid}/transition",
            headers={"X-User-Id": str(adm_id)},
            json={"status": "RE_INSPECT_PENDING"},
        ).status_code == 200
        assert client.post(
            f"/api/qa/capa/{cid}/transition",
            headers={"X-User-Id": str(adm_id)},
            json={"status": "VERIFIED_CLOSED"},
        ).status_code == 200

    # Now reinstatement succeeds!
    ok_re = client.post(
        f"/api/qa/holds/{hold_id}/reinstate",
        headers={"X-User-Id": str(adm_id)},
        json={"reinstatement_notes": "Both CAPAs verified closed and vacuum test passed."},
    )
    assert ok_re.status_code == 200
    assert ok_re.get_json()["data"]["status"] == "REINSTATED"

    csv_resp = client.get("/api/qa/analytics/audits.csv", headers={"X-User-Id": str(adm_id)})
    assert csv_resp.status_code == 200
    assert b"BK-QA-2" in csv_resp.data


def test_qa_ops_rbac_enforcement(qa_app):
    with qa_app.app_context():
        cust_id, tech_uid, _tech_id, _adm_id = _seed_qa_actors()

    client = qa_app.test_client()
    assert client.get("/api/qa/templates").status_code == 401
    assert client.get("/api/qa/templates", headers={"X-User-Id": str(cust_id)}).status_code == 200
    assert client.post("/api/qa/runs", headers={"X-User-Id": str(cust_id)}, json={}).status_code == 403
    assert client.get("/api/qa/capa", headers={"X-User-Id": str(tech_uid)}).status_code == 403
    assert client.post("/api/qa/templates", headers={"X-User-Id": str(cust_id)}, json={}).status_code == 403
