"""
FixConnect - Multi-Warehouse Stock Transfer Test Suite
Tests inter-depot transfer manifest lifecycle, dispatch state transitions,
reconciliation, and transit loss auditing across Auto Nagar, Governorpet, and One Town.
"""

import pytest
from backend.services.multi_warehouse_transfer_service import (
    MultiWarehouseTransferService,
    multi_warehouse_transfer_service
)


class TestMultiWarehouseTransferService:

    @pytest.fixture
    def service(self):
        return MultiWarehouseTransferService()

    def test_create_transfer_manifest_success(self, service):
        items = [
            {"sku": "SKU-CAP-45-5", "quantity": 20, "unit_value_inr": 480.0},
            {"sku": "SKU-GAS-R32", "quantity": 5, "unit_value_inr": 3600.0}
        ]
        res = service.create_transfer_manifest(
            manifest_id="TRF-TEST-001",
            source_wh_id="WH_AUTONAGAR",
            target_wh_id="WH_GOVERNORPET",
            items=items
        )
        assert res["success"] is True
        manifest = res["manifest"]
        assert manifest["status"] == "REQUESTED"
        assert manifest["total_quantity"] == 25
        assert manifest["total_value_inr"] == (20 * 480.0) + (5 * 3600.0)

    def test_create_transfer_manifest_same_warehouse_error(self, service):
        res = service.create_transfer_manifest(
            manifest_id="TRF-TEST-ERR",
            source_wh_id="WH_AUTONAGAR",
            target_wh_id="WH_AUTONAGAR",
            items=[]
        )
        assert res["success"] is False
        assert "cannot be identical" in res["error"]

    def test_manifest_dispatch_and_reconcile_full_success(self, service):
        items = [{"sku": "SKU-WM-PUMP", "quantity": 10, "unit_value_inr": 650.0}]
        service.create_transfer_manifest("TRF-TEST-002", "WH_AUTONAGAR", "WH_ONETOWN", items)

        # Dispatch
        disp = service.dispatch_manifest("TRF-TEST-002")
        assert disp["success"] is True
        assert disp["status"] == "IN_TRANSIT"

        # Receive without discrepancies
        rec = service.receive_and_reconcile_manifest("TRF-TEST-002", received_items=items)
        assert rec["success"] is True
        assert rec["status"] == "RECONCILED"
        assert rec["losses_recorded"] == 0

    def test_manifest_reconcile_with_discrepancy(self, service):
        items = [{"sku": "SKU-CAP-45-5", "quantity": 10, "unit_value_inr": 480.0}]
        service.create_transfer_manifest("TRF-TEST-003", "WH_AUTONAGAR", "WH_ONETOWN", items)
        service.dispatch_manifest("TRF-TEST-003")

        losses = [{"sku": "SKU-CAP-45-5", "quantity": 2, "reason": "Damaged in transit / dented casing"}]
        rec = service.receive_and_reconcile_manifest("TRF-TEST-003", received_items=items[:8], damaged_or_lost_items=losses)
        assert rec["success"] is True
        assert rec["status"] == "RECONCILED_WITH_DISCREPANCY"
        assert rec["losses_recorded"] == 1
        assert len(service.transit_loss_logs) == 1
