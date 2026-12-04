"""
API integration, concurrency/conflict, and RBAC tests for Branch Operations (/api/branches/*).
"""

from datetime import date, timedelta
import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import Technician, User
from backend.domains.branch_ops.validators import compute_gstin_check_char


def _gstin(prefix14: str) -> str:
    return prefix14 + compute_gstin_check_char(prefix14)


@pytest.fixture()
def branch_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_branch_actors():
    cust_u = User(email="br.cust@fixconnect.test", phone="9600000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    tech_u = User(email="br.tech@fixconnect.test", phone="9600000002", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    adm_u = User(email="br.adm@fixconnect.test", phone="9600000003", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust_u, tech_u, adm_u])
    db.session.flush()
    tech = Technician(
        user_id=tech_u.id,
        name="Ramesh Branch Lead",
        experience_years=6,
        base_area="Benz Circle",
        city="Vijayawada",
        latitude=16.5062,
        longitude=80.6480,
        is_verified=True,
    )
    db.session.add(tech)
    db.session.commit()
    return cust_u.id, tech_u.id, tech.id, adm_u.id


def test_branch_onboarding_staffing_capacity_royalty_and_escalation_lifecycle(branch_app):
    with branch_app.app_context():
        cust_uid, _tech_uid, tech_id, adm_uid = _seed_branch_actors()

    client = branch_app.test_client()

    # Create primary branch + secondary branch
    b1_resp = client.post(
        "/api/branches",
        headers={"X-User-Id": str(adm_uid)},
        json={
            "branch_code": "VJA-HUB-01",
            "name": "Vijayawada Central Hub",
            "branch_type": "FRANCHISE",
            "city": "Vijayawada",
            "state_code": "AP",
            "pincode": "520010",
            "latitude": 16.5062,
            "longitude": 80.6480,
            "gstin": _gstin("37AABCU9603R1Z"),
            "daily_bay_capacity": 6,
            "status": "ONBOARDING",
        },
    )
    assert b1_resp.status_code == 201
    b1_id = b1_resp.get_json()["data"]["id"]

    # Duplicate code -> 409
    dup_resp = client.post(
        "/api/branches",
        headers={"X-User-Id": str(adm_uid)},
        json={
            "branch_code": "VJA-HUB-01",
            "name": "Duplicate Hub",
            "city": "Vijayawada",
            "state_code": "37",
            "pincode": "520010",
            "latitude": 16.5062,
            "longitude": 80.6480,
            "gstin": _gstin("37AABCU9603R1Z"),
        },
    )
    assert dup_resp.status_code == 409

    b2_resp = client.post(
        "/api/branches",
        headers={"X-User-Id": str(adm_uid)},
        json={
            "branch_code": "GNT-HUB-01",
            "name": "Guntur Hub",
            "branch_type": "COMPANY_HUB",
            "city": "Guntur",
            "state_code": "37",
            "pincode": "522001",
            "latitude": 16.3067,
            "longitude": 80.4365,
            "gstin": _gstin("37AAACR5055K1Z"),
            "status": "ACTIVE",
        },
    )
    assert b2_resp.status_code == 201
    b2_id = b2_resp.get_json()["data"]["id"]

    # Activate branch 1 and assign staff (60% + overflow 50% rejected)
    assert client.patch(
        f"/api/branches/{b1_id}/status",
        headers={"X-User-Id": str(adm_uid)},
        json={"status": "ACTIVE"},
    ).status_code == 200

    st1 = client.post(
        f"/api/branches/{b1_id}/staff",
        headers={"X-User-Id": str(adm_uid)},
        json={"technician_id": tech_id, "role_title": "LEAD_TECH", "allocation_pct": 60},
    )
    assert st1.status_code == 201
    assert client.post(
        f"/api/branches/{b2_id}/staff",
        headers={"X-User-Id": str(adm_uid)},
        json={"technician_id": tech_id, "allocation_pct": 50},
    ).status_code == 409

    # Capacity window setup & overbooking guard
    cap_day = (date.today() + timedelta(days=1)).isoformat()
    assert client.put(
        f"/api/branches/{b1_id}/capacity",
        headers={"X-User-Id": str(adm_uid)},
        json={"window_date": cap_day, "slot_name": "MORNING", "total_bays": 3, "blocked_bays": 1},
    ).status_code == 200

    res_ok = client.post(
        f"/api/branches/{b1_id}/capacity/reserve",
        headers={"X-User-Id": str(adm_uid)},
        json={"window_date": cap_day, "slot_name": "MORNING", "bays": 2},
    )
    assert res_ok.status_code == 200
    assert res_ok.get_json()["data"]["available_bays"] == 0

    assert client.post(
        f"/api/branches/{b1_id}/capacity/reserve",
        headers={"X-User-Id": str(adm_uid)},
        json={"window_date": cap_day, "slot_name": "MORNING", "bays": 1},
    ).status_code == 409

    # Nearest active branch lookup for customer
    near = client.get("/api/branches/nearest?lat=16.5060&lon=80.6470", headers={"X-User-Id": str(cust_uid)})
    assert near.status_code == 200
    assert near.get_json()["data"]["branches"][0]["branch_code"] == "VJA-HUB-01"

    # Royalty draft -> approve -> settle -> CSV export
    set_resp = client.post(
        f"/api/branches/{b1_id}/settlements",
        headers={"X-User-Id": str(adm_uid)},
        json={"period_month": "2026-12", "gross_revenue": "250000.00", "parts_passthrough": "50000.00"},
    )
    assert set_resp.status_code == 201
    sid = set_resp.get_json()["data"]["id"]
    assert client.post(f"/api/branches/settlements/{sid}/approve", headers={"X-User-Id": str(adm_uid)}).status_code == 200
    assert client.post(
        f"/api/branches/settlements/{sid}/settle",
        headers={"X-User-Id": str(adm_uid)},
        json={"utr_reference": "HDFC2612040001"},
    ).status_code == 200

    csv_resp = client.get("/api/branches/analytics/royalties.csv", headers={"X-User-Id": str(adm_uid)})
    assert csv_resp.status_code == 200
    assert b"VJA-HUB-01" in csv_resp.data

    # Escalation transfer
    esc_resp = client.post(
        "/api/branches/escalations",
        headers={"X-User-Id": str(adm_uid)},
        json={"booking_id": "BK-4040", "from_branch_id": b1_id, "to_branch_id": b2_id, "reason": "Full morning bays", "priority": "HIGH"},
    )
    assert esc_resp.status_code == 201
    esc_id = esc_resp.get_json()["data"]["id"]
    assert client.post(
        f"/api/branches/escalations/{esc_id}/decision",
        headers={"X-User-Id": str(adm_uid)},
        json={"status": "ACCEPTED"},
    ).status_code == 200

    ov = client.get("/api/branches/analytics/overview", headers={"X-User-Id": str(adm_uid)})
    assert ov.status_code == 200
    assert ov.get_json()["data"]["total_branches"] == 2


def test_branch_ops_rbac_enforcement(branch_app):
    with branch_app.app_context():
        cust_uid, tech_uid, _tech_id, _adm_uid = _seed_branch_actors()

    client = branch_app.test_client()
    assert client.get("/api/branches/directory").status_code == 401
    assert client.get("/api/branches/directory", headers={"X-User-Id": str(cust_uid)}).status_code == 200
    assert client.post("/api/branches", headers={"X-User-Id": str(cust_uid)}, json={}).status_code == 403
    assert client.get("/api/branches", headers={"X-User-Id": str(tech_uid)}).status_code == 403
    assert client.get("/api/branches/analytics/overview", headers={"X-User-Id": str(cust_uid)}).status_code == 403
