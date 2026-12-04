"""
Integration, DB Persistence & RBAC tests for Persisted Spare Parts Catalog,
Booking Reservations/Releases, Audit Logs, and 1-Click ROP Reorder PO Generation.
"""

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User
from backend.services.inventory_service import InventoryService


@pytest.fixture()
def inv_parts_app():
    app = create_app("testing")
    InventoryService._catalog.clear()
    InventoryService._reservations.clear()
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
    InventoryService._catalog.clear()
    InventoryService._reservations.clear()


def _seed_inv_users():
    cust = User(email="parts.cust@fixconnect.test", phone="9777777701", password_hash="x", role="CUSTOMER", status="ACTIVE")
    tech = User(email="parts.tech@fixconnect.test", phone="9777777702", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    admin = User(email="parts.admin@fixconnect.test", phone="9777777703", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust, tech, admin])
    db.session.commit()
    return cust.id, tech.id, admin.id


def test_persisted_parts_reservation_release_and_stock_adjustment(inv_parts_app):
    with inv_parts_app.app_context():
        cust_uid, tech_uid, admin_uid = _seed_inv_users()

    client = inv_parts_app.test_client()

    # Catalog seeds into SQLite and returns initial stock
    part_before = client.get("/api/inventory/parts/PRT-WM-001").get_json()["data"]
    assert part_before["stock_quantity"] == 45

    # Reserve 3 units for booking -> persists decrement & reservation row
    res = client.post(
        "/api/inventory/reserve",
        headers={"X-User-Id": str(tech_uid)},
        json={"booking_id": "BK-PART-10", "part_id": "PRT-WM-001", "quantity": 3},
    )
    assert res.status_code == 200

    # Clear in-memory catalog cache -> DB must still reflect stock=42 and reservation
    InventoryService._catalog.clear()
    part_after = client.get("/api/inventory/parts/PRT-WM-001").get_json()["data"]
    assert part_after["stock_quantity"] == 42

    bk_res = client.get("/api/inventory/reservations/BK-PART-10", headers={"X-User-Id": str(cust_uid)}).get_json()["data"]
    assert len(bk_res) == 1
    assert bk_res[0]["quantity"] == 3
    assert bk_res[0]["status"] == "RESERVED"

    # Release reservation restores stock to 45
    rel = client.post(
        "/api/inventory/reservations/PRT-WM-001/release",
        headers={"X-User-Id": str(tech_uid)},
        json={"booking_id": "BK-PART-10"},
    )
    assert rel.status_code == 200
    assert client.get("/api/inventory/parts/PRT-WM-001").get_json()["data"]["stock_quantity"] == 45

    # Non-admin blocked from stock adjustments or creating parts
    assert client.post("/api/inventory/parts", headers={"X-User-Id": str(cust_uid)}, json={}).status_code == 403
    assert client.post("/api/inventory/parts/PRT-WM-001/adjust", headers={"X-User-Id": str(tech_uid)}, json={"delta_quantity": 5}).status_code == 403


def test_create_part_low_stock_alert_and_one_click_reorder_po(inv_parts_app):
    with inv_parts_app.app_context():
        cust_uid, _, admin_uid = _seed_inv_users()

    client = inv_parts_app.test_client()

    # Admin creates new spare part with stock below reorder threshold (3 <= 8)
    cr = client.post(
        "/api/inventory/parts",
        headers={"X-User-Id": str(admin_uid)},
        json={
            "part_id": "PRT-RO-099",
            "sku": "MEM-RO-100GPD",
            "name": "100 GPD Polyamide RO Membrane",
            "category": "RO Purifier",
            "base_price": 850.0,
            "stock_quantity": 3,
            "reorder_threshold": 8,
            "compatible_brands": ["Kent", "Aquaguard", "Pureit"],
        },
    )
    assert cr.status_code == 201
    assert cr.get_json()["data"]["low_stock"] is True

    # Verify compatibility check works on newly persisted DB part
    compat = client.get("/api/inventory/parts/PRT-RO-099/compatibility?brand=Kent").get_json()["data"]
    assert compat["is_compatible"] is True

    # Low stock alert endpoint lists PRT-RO-099
    low_res = client.get("/api/inventory/procurement/low-stock", headers={"X-User-Id": str(admin_uid)})
    assert low_res.status_code == 200
    low_ids = [p["part_id"] for p in low_res.get_json()["data"]["parts"]]
    assert "PRT-RO-099" in low_ids

    # Non-admin blocked from reorder PO
    assert client.post("/api/inventory/procurement/reorder-po", headers={"X-User-Id": str(cust_uid)}, json={}).status_code == 403

    # 1-Click Reorder PO converts low-stock alert into persisted 18% GST PurchaseOrder
    rop_po = client.post(
        "/api/inventory/procurement/reorder-po",
        headers={"X-User-Id": str(admin_uid)},
        json={"distributor_id": "DIST_VJA_01", "reorder_quantity": 20},
    )
    assert rop_po.status_code == 201
    po_data = rop_po.get_json()["data"]
    assert po_data["status"] == "ISSUED"
    assert any(it["sku"] == "MEM-RO-100GPD" and it["quantity"] == 20 for it in po_data["items"])
