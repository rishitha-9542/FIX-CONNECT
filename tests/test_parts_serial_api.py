"""
API integration, IDOR & RBAC tests for Serialized Parts & Van Stock (/api/parts-serial/*).
"""

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User


@pytest.fixture()
def parts_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_parts_users():
    cust = User(email="ps.cust@fixconnect.test", phone="9050000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    t1 = User(email="ps.tech1@fixconnect.test", phone="9050000002", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    t2 = User(email="ps.tech2@fixconnect.test", phone="9050000003", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    adm = User(email="ps.adm@fixconnect.test", phone="9050000004", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust, t1, t2, adm])
    db.session.commit()
    return cust.id, t1.id, t2.id, adm.id


def test_serialized_mint_van_issue_scan_install_quarantine_and_idor(parts_app):
    with parts_app.app_context():
        cust_id, t1_id, t2_id, adm_id = _seed_parts_users()

    client = parts_app.test_client()

    # Customer cannot mint or view serialized units
    assert client.get("/api/parts-serial/units", headers={"X-User-Id": str(cust_id)}).status_code == 403
    assert client.post("/api/parts-serial/units/mint", headers={"X-User-Id": str(t1_id)}, json={}).status_code == 403

    # Admin mints 2 units
    mint_resp = client.post(
        "/api/parts-serial/units/mint",
        headers={"X-User-Id": str(adm_id)},
        json={
            "sku": "PCB-INV-440",
            "part_name": "Inverter Main Control PCB",
            "batch_number": "B26DEC",
            "quantity": 2,
            "start_sequence": 10,
            "unit_cost": 3200,
        },
    )
    assert mint_resp.status_code == 201
    units = mint_resp.get_json()["data"]["units"]
    assert len(units) == 2
    u1_id = units[0]["id"]
    u2_id = units[1]["id"]

    # Issue unit 1 to Technician 1 van
    issue_resp = client.post(
        f"/api/parts-serial/units/{u1_id}/issue-van",
        headers={"X-User-Id": str(adm_id)},
        json={"technician_id": t1_id, "van_code": "VAN-VJA-04", "max_hold_days": 10},
    )
    assert issue_resp.status_code == 200
    assert issue_resp.get_json()["data"]["unit"]["status"] == "IN_VAN_STOCK"

    # Technician 2 IDOR block on tracing or consuming Tech 1's unit
    assert client.get(f"/api/parts-serial/units/{u1_id}/trace", headers={"X-User-Id": str(t2_id)}).status_code == 403
    assert (
        client.post(
            f"/api/parts-serial/units/{u1_id}/consume",
            headers={"X-User-Id": str(t2_id)},
            json={"booking_id": "FC-BK-999"},
        ).status_code
        == 403
    )

    # Technician 1 verifies scan and installs on booking
    scan_resp = client.post(
        f"/api/parts-serial/units/{u1_id}/scan-verify",
        headers={"X-User-Id": str(t1_id)},
        json={"scanned_raw_string": units[0]["composite_barcode_text"]},
    )
    assert scan_resp.status_code == 200
    assert scan_resp.get_json()["data"]["scan_verification"]["valid"] is True

    consume_resp = client.post(
        f"/api/parts-serial/units/{u1_id}/consume",
        headers={"X-User-Id": str(t1_id)},
        json={"booking_id": "FC-BK-2026-881", "warranty_months": 12},
    )
    assert consume_resp.status_code == 200
    assert consume_resp.get_json()["data"]["status"] == "CONSUMED_ON_JOB"

    trace = client.get(f"/api/parts-serial/units/{u1_id}/trace", headers={"X-User-Id": str(t1_id)})
    assert len(trace.get_json()["data"]["custody_timeline"]) == 4

    # Admin quarantines unit 2 and disposes to OEM RMA
    q_resp = client.post(
        f"/api/parts-serial/units/{u2_id}/quarantine",
        headers={"X-User-Id": str(adm_id)},
        json={"defect_category": "DOA_FACTORY", "severity": "CRITICAL", "reason_notes": "Burnt capacitor on bench test"},
    )
    assert q_resp.status_code == 201
    hold_id = q_resp.get_json()["data"]["quarantine_hold"]["id"]

    res_resp = client.post(
        f"/api/parts-serial/quarantine/{hold_id}/resolve",
        headers={"X-User-Id": str(adm_id)},
        json={"disposition": "RETURN_TO_OEM_RMA"},
    )
    assert res_resp.status_code == 200
    assert res_resp.get_json()["data"]["unit"]["status"] == "RETURNED_TO_VENDOR"
