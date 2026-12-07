"""
Integration, DB Persistence & RBAC tests for Admin Inventory Procurement &
Multi-Warehouse Transfer routes (/api/inventory/procurement/... and /transfers/...).
"""

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User
from backend.services.inventory_procurement_service import inventory_procurement_service
from backend.services.multi_warehouse_transfer_service import multi_warehouse_transfer_service


@pytest.fixture()
def app_ctx():
    app = create_app("testing")
    inventory_procurement_service.purchase_orders.clear()
    multi_warehouse_transfer_service.transfer_manifests.clear()
    multi_warehouse_transfer_service.transit_loss_logs.clear()
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
    inventory_procurement_service.purchase_orders.clear()
    multi_warehouse_transfer_service.transfer_manifests.clear()
    multi_warehouse_transfer_service.transit_loss_logs.clear()


def _create_actors():
    cust = User(email="cust.inv@fixconnect.test", phone="9111111101", password_hash="x", role="CUSTOMER", status="ACTIVE")
    admin = User(email="admin.inv@fixconnect.test", phone="9111111102", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust, admin])
    db.session.commit()
    return cust.id, admin.id


def test_procurement_rbac_and_eoq_quotes(app_ctx):
    with app_ctx.app_context():
        cust_uid, admin_uid = _create_actors()

    client = app_ctx.test_client()

    # Unauthenticated & non-admin blocked
    assert client.get("/api/inventory/procurement/summary").status_code == 401
    assert client.get("/api/inventory/procurement/summary", headers={"X-User-Id": str(cust_uid)}).status_code == 403
    assert client.post("/api/inventory/procurement/eoq", json={}, headers={"X-User-Id": str(cust_uid)}).status_code == 403

    # Summary succeeds for admin
    sum_res = client.get("/api/inventory/procurement/summary", headers={"X-User-Id": str(admin_uid)})
    assert sum_res.status_code == 200
    summary = sum_res.get_json()["data"]
    assert summary["total_catalog_skus"] > 0
    assert summary["total_stock_value_inr"] > 0

    # EOQ + ROP calculation
    eoq_res = client.post(
        "/api/inventory/procurement/eoq",
        headers={"X-User-Id": str(admin_uid)},
        json={
            "annual_demand_units": 1200,
            "ordering_cost_per_po": 250,
            "annual_holding_cost_per_unit": 45,
            "daily_usage_units": 5,
            "lead_time_days": 3,
        },
    )
    assert eoq_res.status_code == 200
    eoq_data = eoq_res.get_json()["data"]
    assert eoq_data["eoq_units"] == 115
    assert eoq_data["reorder_point"]["reorder_point_units"] == 21

    assert client.post(
        "/api/inventory/procurement/eoq",
        headers={"X-User-Id": str(admin_uid)},
        json={"annual_demand_units": -5, "ordering_cost_per_po": 100, "annual_holding_cost_per_unit": 10},
    ).status_code == 400

    # Quote evaluation
    quote_res = client.post(
        "/api/inventory/procurement/quotes/evaluate",
        headers={"X-User-Id": str(admin_uid)},
        json={
            "sku": "SKU-CAP-45-5",
            "required_quantity": 20,
            "vendor_quotes": [
                {"distributor_id": "DIST_VJA_01", "unit_price_inr": 420.0, "shipping_fee_inr": 100.0, "promised_lead_days": 1},
                {"distributor_id": "DIST_GNT_01", "unit_price_inr": 440.0, "shipping_fee_inr": 300.0, "promised_lead_days": 2},
            ],
        },
    )
    assert quote_res.status_code == 200
    assert quote_res.get_json()["data"]["recommended_bid"]["distributor_id"] == "DIST_VJA_01"


def test_purchase_order_db_persistence_and_lifecycle(app_ctx):
    with app_ctx.app_context():
        cust_uid, admin_uid = _create_actors()

    client = app_ctx.test_client()

    # Non-admin blocked
    assert client.post("/api/inventory/procurement/orders", json={}, headers={"X-User-Id": str(cust_uid)}).status_code == 403

    # Create PO with server-side 18% GST calculation
    create_res = client.post(
        "/api/inventory/procurement/orders",
        headers={"X-User-Id": str(admin_uid)},
        json={
            "po_number": "PO-VJA-TEST-901",
            "distributor_id": "DIST_VJA_01",
            "destination_hub": "Auto Nagar Central Hub",
            "line_items": [{"sku": "SKU-CAP-45-5", "description": "Capacitor 45/5 uF", "quantity": 10, "unit_rate": 400.0}],
        },
    )
    assert create_res.status_code == 201
    po = create_res.get_json()["data"]
    assert po["status"] == "ISSUED"
    assert po["subtotal"] == 4000.0
    assert po["gst_amount"] == 720.0
    assert po["grand_total"] == 4720.0

    # Simulate process restart / memory clear: must load seamlessly from SQLite
    inventory_procurement_service.purchase_orders.clear()
    list_res = client.get("/api/inventory/procurement/orders", headers={"X-User-Id": str(admin_uid)})
    assert list_res.status_code == 200
    orders = list_res.get_json()["data"]
    assert len(orders) == 1
    assert orders[0]["po_number"] == "PO-VJA-TEST-901"

    # Advance PO lifecycle across states using DB-backed lookup
    for status in ("IN_TRANSIT", "RECEIVED", "QC_PASSED", "STOCKED_IN_WAREHOUSE"):
        adv = client.post(
            "/api/inventory/procurement/orders/PO-VJA-TEST-901/status",
            headers={"X-User-Id": str(admin_uid)},
            json={"new_status": status},
        )
        assert adv.status_code == 200
        assert adv.get_json()["data"]["new_status"] == status

    # Invalid state transition rejected
    bad_adv = client.post(
        "/api/inventory/procurement/orders/PO-VJA-TEST-901/status",
        headers={"X-User-Id": str(admin_uid)},
        json={"new_status": "ISSUED"},
    )
    assert bad_adv.status_code == 400


def test_warehouse_transfer_manifest_persistence_and_reconciliation(app_ctx):
    with app_ctx.app_context():
        cust_uid, admin_uid = _create_actors()

    client = app_ctx.test_client()

    # RBAC check
    assert client.get("/api/inventory/transfers", headers={"X-User-Id": str(cust_uid)}).status_code == 403

    # Identical source/target rejected
    bad_trf = client.post(
        "/api/inventory/transfers",
        headers={"X-User-Id": str(admin_uid)},
        json={
            "source_wh_id": "WH_AUTONAGAR",
            "target_wh_id": "WH_AUTONAGAR",
            "items": [{"sku": "SKU-CAP-45-5", "quantity": 5, "unit_value_inr": 420.0}],
        },
    )
    assert bad_trf.status_code == 400

    # Create manifest in REQUESTED state
    cr = client.post(
        "/api/inventory/transfers",
        headers={"X-User-Id": str(admin_uid)},
        json={
            "manifest_id": "TRF-VJA-TEST-501",
            "source_wh_id": "WH_AUTONAGAR",
            "target_wh_id": "WH_GOVERNORPET",
            "items": [{"sku": "SKU-GAS-R32", "description": "R32 Eco Canister", "quantity": 6, "unit_value_inr": 3500.0}],
            "auto_dispatch": False,
        },
    )
    assert cr.status_code == 201
    assert cr.get_json()["data"]["status"] == "REQUESTED"
    assert cr.get_json()["data"]["total_value_inr"] == 21000.0

    # Simulate restart / clear in-memory cache; dispatch & reconcile from DB
    multi_warehouse_transfer_service.transfer_manifests.clear()
    disp = client.post("/api/inventory/transfers/TRF-VJA-TEST-501/dispatch", headers={"X-User-Id": str(admin_uid)})
    assert disp.status_code == 200
    assert disp.get_json()["data"]["status"] == "IN_TRANSIT"

    rec = client.post(
        "/api/inventory/transfers/TRF-VJA-TEST-501/receive",
        headers={"X-User-Id": str(admin_uid)},
        json={
            "received_items": [{"sku": "SKU-GAS-R32", "quantity": 5}],
            "damaged_or_lost_items": [{"sku": "SKU-GAS-R32", "quantity": 1, "reason": "Valve seal damage"}],
        },
    )
    assert rec.status_code == 200
    assert rec.get_json()["data"]["status"] == "RECONCILED_WITH_DISCREPANCY"
    assert rec.get_json()["data"]["losses_recorded"] == 1

    # Verify DB listing shows persisted reconciled manifest
    multi_warehouse_transfer_service.transfer_manifests.clear()
    listed = client.get("/api/inventory/transfers", headers={"X-User-Id": str(admin_uid)})
    assert listed.status_code == 200
    manifests = listed.get_json()["data"]
    assert len(manifests) == 1
    assert manifests[0]["status"] == "RECONCILED_WITH_DISCREPANCY"
    assert len(manifests[0]["transit_losses"]) == 1
