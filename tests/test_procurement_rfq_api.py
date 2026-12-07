"""
API integration & RBAC tests for Multi-Vendor Procurement RFQ (/api/procurement-rfq/*).
"""

from datetime import date, timedelta
import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User


@pytest.fixture()
def rfq_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_rfq_users():
    cust = User(email="rfq.cust@fixconnect.test", phone="9060000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    adm = User(email="rfq.adm@fixconnect.test", phone="9060000002", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust, adm])
    db.session.commit()
    return cust.id, adm.id


def test_rfq_bidding_scoring_award_and_rate_contract_enforcement(rfq_app):
    with rfq_app.app_context():
        cust_id, adm_id = _seed_rfq_users()

    client = rfq_app.test_client()
    deadline = (date.today() + timedelta(days=10)).isoformat()

    # Non-admin blocked
    assert client.get("/api/procurement-rfq/rfqs", headers={"X-User-Id": str(cust_id)}).status_code == 403

    # Admin publishes RFQ
    rfq_resp = client.post(
        "/api/procurement-rfq/rfqs",
        headers={"X-User-Id": str(adm_id)},
        json={
            "title": "Q4 Inverter PCB Procurement",
            "sku": "PCB-DAIKIN-15T",
            "part_description": "Daikin R32 Outdoor PCB Module",
            "quantity_requested": 20,
            "target_unit_price": 4200,
            "bidding_deadline": deadline,
            "price_weight_pct": 55,
            "lead_time_weight_pct": 25,
            "quality_weight_pct": 20,
        },
    )
    assert rfq_resp.status_code == 201
    rfq_id = rfq_resp.get_json()["data"]["id"]

    # Vendor 1 vs Vendor 2 quotes
    b1 = client.post(
        f"/api/procurement-rfq/rfqs/{rfq_id}/bids",
        headers={"X-User-Id": str(adm_id)},
        json={
            "vendor_name": "Andhra Spares Syndicate",
            "vendor_gstin": "37AABCU9603R1ZM",
            "quoted_unit_price": 4300,
            "lead_time_days": 8,
            "warranty_months": 6,
            "oem_tier": "TIER_2_AFTERMARKET",
        },
    )
    assert b1.status_code == 201

    b2 = client.post(
        f"/api/procurement-rfq/rfqs/{rfq_id}/bids",
        headers={"X-User-Id": str(adm_id)},
        json={
            "vendor_name": "Daikin Authorized Regional Hub",
            "vendor_gstin": "37AABCU9603R1ZN",
            "quoted_unit_price": 4100,
            "lead_time_days": 3,
            "warranty_months": 12,
            "oem_tier": "TIER_1_OEM",
        },
    )
    assert b2.status_code == 201
    win_bid_id = b2.get_json()["data"]["id"]

    # Evaluate ranked bids
    ev = client.get(f"/api/procurement-rfq/rfqs/{rfq_id}/evaluate", headers={"X-User-Id": str(adm_id)})
    assert ev.status_code == 200
    ranked = ev.get_json()["data"]["ranked_bids"]
    assert ranked[0]["id"] == win_bid_id
    assert ev.get_json()["data"]["rfq"]["status"] == "EVALUATION"

    # Award winning bid & lock rate contract
    aw = client.post(
        f"/api/procurement-rfq/rfqs/{rfq_id}/award",
        headers={"X-User-Id": str(adm_id)},
        json={"winning_bid_id": win_bid_id, "lock_rate_contract": True, "contract_validity_days": 180},
    )
    assert aw.status_code == 201
    assert aw.get_json()["data"]["rate_contract"]["locked_unit_price"] == 4100.0

    # Re-awarding closed RFQ rejected
    assert (
        client.post(
            f"/api/procurement-rfq/rfqs/{rfq_id}/award",
            headers={"X-User-Id": str(adm_id)},
            json={"winning_bid_id": win_bid_id},
        ).status_code
        == 409
    )

    # Check higher spot quote triggers contract variance warning
    spot = client.post(
        "/api/procurement-rfq/rate-contracts/check-spot",
        headers={"X-User-Id": str(adm_id)},
        json={"sku": "PCB-DAIKIN-15T", "spot_unit_price": 4510},
    )
    assert spot.status_code == 200
    assert spot.get_json()["data"]["exceeds_contract"] is True
    assert spot.get_json()["data"]["variance_pct"] == 10.0
