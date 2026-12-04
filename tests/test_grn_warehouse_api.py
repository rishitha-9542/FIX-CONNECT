"""
API integration & RBAC tests for GRN Receiving, Dock QC & Bin Putaway (/api/grn-warehouse/*).
"""

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User


@pytest.fixture()
def grn_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_grn_users():
    tech = User(email="grn.tech@fixconnect.test", phone="9070000001", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    adm = User(email="grn.adm@fixconnect.test", phone="9070000002", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([tech, adm])
    db.session.commit()
    return tech.id, adm.id


def test_grn_shortage_claim_dock_qc_bin_capacity_and_putaway(grn_app):
    with grn_app.app_context():
        tech_id, adm_id = _seed_grn_users()

    client = grn_app.test_client()

    # Non-admin blocked
    assert client.get("/api/grn-warehouse/grns", headers={"X-User-Id": str(tech_id)}).status_code == 403

    # Register small bin (cap 15) and larger bin (cap 50)
    b_small = client.post(
        "/api/grn-warehouse/bins",
        headers={"X-User-Id": str(adm_id)},
        json={"bin_code": "VJA-SMALL-01", "zone_type": "ESD_SENSITIVE", "aisle": "A1", "rack_level": "L1", "capacity_units": 15},
    )
    assert b_small.status_code == 201
    small_bin_id = b_small.get_json()["data"]["id"]

    b_large = client.post(
        "/api/grn-warehouse/bins",
        headers={"X-User-Id": str(adm_id)},
        json={"bin_code": "VJA-LARGE-02", "zone_type": "ESD_SENSITIVE", "aisle": "A2", "rack_level": "L1", "capacity_units": 50},
    )
    assert b_large.status_code == 201
    large_bin_id = b_large.get_json()["data"]["id"]

    # Create GRN with shortage (expected 30, received 25 -> auto shortage variance claim for 5 units)
    grn_resp = client.post(
        "/api/grn-warehouse/grns",
        headers={"X-User-Id": str(adm_id)},
        json={
            "po_reference": "PO-2026-990",
            "vendor_name": "LG Components Depot",
            "invoice_number": "LG-INV-551",
            "sku": "PCB-LG-55",
            "part_description": "LG Inverter PCB Assembly",
            "expected_qty": 30,
            "received_qty": 25,
            "unit_cost": 2000,
        },
    )
    assert grn_resp.status_code == 201
    grn_id = grn_resp.get_json()["data"]["grn"]["id"]
    short_claim = grn_resp.get_json()["data"]["shortage_claim"]
    assert short_claim["variance_type"] == "SHORTAGE"
    assert short_claim["discrepancy_qty"] == 5
    assert short_claim["claim_amount"] == 10000.0

    # Dock QC without bin -> PUTAWAY_PARTIAL
    qc_resp = client.post(
        f"/api/grn-warehouse/grns/{grn_id}/qc",
        headers={"X-User-Id": str(adm_id)},
        json={"defects_found": 0, "aql_threshold_pct": 2.5},
    )
    assert qc_resp.status_code == 200
    assert qc_resp.get_json()["data"]["grn"]["status"] == "PUTAWAY_PARTIAL"
    assert qc_resp.get_json()["data"]["grn"]["accepted_qty"] == 25

    # Putaway into too-small bin blocked (409)
    assert (
        client.post(
            f"/api/grn-warehouse/grns/{grn_id}/putaway",
            headers={"X-User-Id": str(adm_id)},
            json={"bin_id": small_bin_id},
        ).status_code
        == 409
    )

    # Putaway into large bin succeeds & updates bin occupancy
    put_resp = client.post(
        f"/api/grn-warehouse/grns/{grn_id}/putaway",
        headers={"X-User-Id": str(adm_id)},
        json={"bin_id": large_bin_id},
    )
    assert put_resp.status_code == 200
    assert put_resp.get_json()["data"]["grn"]["status"] == "COMPLETED_PUTAWAY"
    assert put_resp.get_json()["data"]["bin"]["occupied_units"] == 25

    # Settle shortage variance claim
    settle_claim = client.post(
        f"/api/grn-warehouse/variance-claims/{short_claim['id']}/status",
        headers={"X-User-Id": str(adm_id)},
        json={"status": "CREDIT_SETTLED"},
    )
    assert settle_claim.status_code == 200
    assert settle_claim.get_json()["data"]["status"] == "CREDIT_SETTLED"
