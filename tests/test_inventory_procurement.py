"""
FixConnect - Inventory Procurement & EOQ Optimization Test Suite
Tests Wilson-Harris Economic Order Quantity, Reorder Point with safety stock,
distributor quote evaluation, and Purchase Order state machine transitions.
"""

import pytest
from backend.services.inventory_procurement_service import (
    InventoryProcurementService,
    inventory_procurement_service
)


class TestInventoryProcurementService:

    @pytest.fixture
    def service(self):
        return InventoryProcurementService()

    def test_calculate_economic_order_quantity(self, service):
        # D = 1200 units/year, S = Rs 250/PO, H = Rs 45/unit/year
        # EOQ = sqrt( (2 * 1200 * 250) / 45 ) = sqrt( 600,000 / 45 ) = sqrt( 13333.33 ) ≈ 115 units
        res = service.calculate_economic_order_quantity(
            annual_demand_units=1200,
            ordering_cost_per_po=250,
            annual_holding_cost_per_unit=45
        )
        assert res["eoq_units"] == 115
        assert res["orders_per_year"] > 10.0
        assert res["total_inventory_cost"] > 0

    def test_calculate_economic_order_quantity_invalid_inputs(self, service):
        res = service.calculate_economic_order_quantity(-10, 0, 45)
        assert res["eoq_units"] == 0
        assert "must be positive" in res["error"]

    def test_calculate_reorder_point_with_safety_stock(self, service):
        # Daily usage = 5 units, lead time = 3 days, Z = 1.65, std dev = 2
        # Base = 15, Safety stock = 1.65 * sqrt(3) * 2 = 1.65 * 1.732 * 2 ≈ 5.71 -> 6 units
        # ROP = 15 + 6 = 21 units
        res = service.calculate_reorder_point_with_safety_stock(
            daily_usage_units=5,
            lead_time_days=3,
            service_level_z_score=1.65,
            demand_std_dev=2.0
        )
        assert res["lead_time_demand"] == 15.0
        assert res["safety_stock_units"] == 6
        assert res["reorder_point_units"] == 21

    def test_evaluate_distributor_quotations(self, service):
        quotes = [
            {
                "distributor_id": "DIST_VJA_01",
                "unit_price_inr": 480.0,
                "shipping_fee_inr": 100.0,
                "promised_lead_days": 1
            },
            {
                "distributor_id": "DIST_GNT_01",
                "unit_price_inr": 460.0,
                "shipping_fee_inr": 400.0,
                "promised_lead_days": 3
            }
        ]
        res = service.evaluate_distributor_quotations("SKU-CAP-45-5", 50, quotes)
        assert res["quotes_evaluated_count"] == 2
        assert res["recommended_bid"] is not None

    def test_purchase_order_lifecycle(self, service):
        po = service.create_purchase_order(
            po_number="PO-2026-TEST-01",
            distributor_id="DIST_VJA_01",
            line_items=[{"sku": "SKU-CAP", "quantity": 10, "unit_rate": 480.0}]
        )
        assert po["status"] == "ISSUED"
        assert po["subtotal"] == 4800.0
        assert po["gst_amount"] == 864.0  # 18%
        assert po["grand_total"] == 5664.0

        # Valid transition: ISSUED -> ACKNOWLEDGED
        trans1 = service.advance_po_status("PO-2026-TEST-01", "ACKNOWLEDGED")
        assert trans1["success"] is True
        assert trans1["new_status"] == "ACKNOWLEDGED"

        # Invalid transition: ACKNOWLEDGED cannot jump directly to STOCKED_IN_WAREHOUSE
        trans_inv = service.advance_po_status("PO-2026-TEST-01", "STOCKED_IN_WAREHOUSE")
        assert trans_inv["success"] is False
        assert "Invalid status transition" in trans_inv["error"]
