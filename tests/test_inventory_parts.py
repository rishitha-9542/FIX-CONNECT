"""
FIXCONNECT - Spare Parts Inventory & Compatibility Tests
Verifies catalog search, brand/model compatibility verification, and warehouse reservations.
"""

import pytest
from backend.services.inventory_service import InventoryService


def test_inventory_parts_listing_and_filtering():
    parts = InventoryService.list_parts(category="Washing Machine")
    assert len(parts) >= 3
    for p in parts:
        assert p["category"] == "Washing Machine"
        assert p["total_price"] > p["base_price"]  # GST applied


def test_part_compatibility_verification():
    # Valve is compatible with Samsung
    comp_samsung = InventoryService.check_compatibility("PRT-WM-001", "Samsung", "Front Load 7kg")
    assert comp_samsung["is_compatible"] is True

    # Valve is NOT compatible with Apple or Sony
    comp_sony = InventoryService.check_compatibility("PRT-WM-001", "Sony", "Bravia")
    assert comp_sony["is_compatible"] is False


def test_part_reservation():
    ok, msg = InventoryService.reserve_part("BK-TEST-INV", "PRT-RF-001", 1)
    assert ok is True
    assert "Reserved 1x" in msg
