"""
API integration, IDOR & RBAC tests for Academy LMS & Calibrated Toolkits (/api/academy/*).
"""

from datetime import date, timedelta
import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User


@pytest.fixture()
def acad_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_academy_users():
    cust = User(email="acad.cust@fixconnect.test", phone="9030000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    t1 = User(email="acad.tech1@fixconnect.test", phone="9030000002", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    t2 = User(email="acad.tech2@fixconnect.test", phone="9030000003", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    adm = User(email="acad.adm@fixconnect.test", phone="9030000004", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust, t1, t2, adm])
    db.session.commit()
    return cust.id, t1.id, t2.id, adm.id


def test_academy_curriculum_exam_practical_signoff_and_rbac(acad_app):
    with acad_app.app_context():
        cust_id, t1_id, t2_id, adm_id = _seed_academy_users()

    client = acad_app.test_client()

    # Sync canonical curriculum as admin (customer forbidden)
    assert client.post("/api/academy/courses/sync", headers={"X-User-Id": str(cust_id)}).status_code == 403
    sync_resp = client.post("/api/academy/courses/sync", headers={"X-User-Id": str(adm_id)})
    assert sync_resp.status_code == 200
    courses = sync_resp.get_json()["data"]["courses"]
    r32_course = next(c for c in courses if c["course_code"] == "MOD_HVAC_02")

    # Initially tech 1 not eligible because mandatory safety course missing
    readiness_before = client.get(f"/api/academy/readiness/{t1_id}", headers={"X-User-Id": str(t1_id)})
    assert readiness_before.status_code == 200
    assert readiness_before.get_json()["data"]["dispatch_eligible"] is False

    # IDOR: tech 2 cannot read tech 1 readiness
    assert client.get(f"/api/academy/readiness/{t1_id}", headers={"X-User-Id": str(t2_id)}).status_code == 403

    # Tech 1 enrolls and passes theory exam -> PRACTICAL_PENDING
    enr_resp = client.post(
        "/api/academy/enrollments",
        headers={"X-User-Id": str(t1_id)},
        json={"course_id": r32_course["id"]},
    )
    assert enr_resp.status_code == 201
    enr_id = enr_resp.get_json()["data"]["id"]

    # Tech 2 cannot submit Tech 1 exam
    assert (
        client.post(
            f"/api/academy/enrollments/{enr_id}/exam",
            headers={"X-User-Id": str(t2_id)},
            json={"answers": {}, "score_pct": 95},
        ).status_code
        == 403
    )

    exam_resp = client.post(
        f"/api/academy/enrollments/{enr_id}/exam",
        headers={"X-User-Id": str(t1_id)},
        json={"answers": {"Q1": 1, "Q2": 1}},
    )
    assert exam_resp.status_code == 200
    assert exam_resp.get_json()["data"]["status"] == "PRACTICAL_PENDING"

    # Admin records passing practical signoff -> CERTIFIED
    signoff_resp = client.post(
        f"/api/academy/enrollments/{enr_id}/signoff",
        headers={"X-User-Id": str(adm_id)},
        json={"lab_score_pct": 94, "safety_checklist_passed": True, "remarks": "Clean R32 nitrogen purge"},
    )
    assert signoff_resp.status_code == 201
    assert signoff_resp.get_json()["data"]["enrollment"]["status"] == "CERTIFIED"

    readiness_after = client.get(f"/api/academy/readiness/{t1_id}", headers={"X-User-Id": str(t1_id)})
    assert readiness_after.status_code == 200
    assert readiness_after.get_json()["data"]["dispatch_eligible"] is True


def test_toolkit_calibration_lockout_and_recovery(acad_app):
    with acad_app.app_context():
        _cust_id, t1_id, _t2_id, adm_id = _seed_academy_users()

    client = acad_app.test_client()
    today = date.today()
    expired_cal = (today - timedelta(days=200)).isoformat()

    # Register tool with 180-day calibration interval -> expired calibration cannot be assigned directly
    tk_resp = client.post(
        "/api/academy/toolkits",
        headers={"X-User-Id": str(adm_id)},
        json={
            "asset_tag": "TOOL-R32-101",
            "tool_type": "MANIFOLD_GAUGE_R32",
            "brand_model": "Testo 550s",
            "serial_number": "TST-550-001",
            "calibration_interval_days": 180,
            "last_calibrated_on": expired_cal,
        },
    )
    assert tk_resp.status_code == 201
    toolkit_id = tk_resp.get_json()["data"]["id"]

    # Assigning expired tool is blocked (409)
    assert (
        client.post(
            f"/api/academy/toolkits/{toolkit_id}/assign",
            headers={"X-User-Id": str(adm_id)},
            json={"technician_id": t1_id},
        ).status_code
        == 409
    )

    # Record fresh calibration -> assign succeeds
    cal_resp = client.post(
        f"/api/academy/toolkits/{toolkit_id}/calibrate",
        headers={"X-User-Id": str(adm_id)},
        json={
            "calibrated_by_lab": "NABL Metrology Vijayawada",
            "certificate_number": "NABL-2026-771",
            "calibrated_on": today.isoformat(),
            "drift_deviation_pct": 0.4,
            "passed": True,
        },
    )
    assert cal_resp.status_code == 201

    assign_resp = client.post(
        f"/api/academy/toolkits/{toolkit_id}/assign",
        headers={"X-User-Id": str(adm_id)},
        json={"technician_id": t1_id},
    )
    assert assign_resp.status_code == 200
    assert assign_resp.get_json()["data"]["status"] == "ISSUED"

    # Simulate failed drift calibration -> triggers LOCKED_OUT and blocks readiness
    fail_cal = client.post(
        f"/api/academy/toolkits/{toolkit_id}/calibrate",
        headers={"X-User-Id": str(adm_id)},
        json={
            "calibrated_by_lab": "NABL Metrology Vijayawada",
            "certificate_number": "NABL-2026-FAIL",
            "calibrated_on": today.isoformat(),
            "drift_deviation_pct": 8.5,
            "passed": False,
        },
    )
    assert fail_cal.status_code == 201
    assert fail_cal.get_json()["data"]["toolkit"]["status"] == "LOCKED_OUT"

    readiness = client.get(f"/api/academy/readiness/{t1_id}", headers={"X-User-Id": str(t1_id)})
    assert readiness.get_json()["data"]["lockout_active"] is True
