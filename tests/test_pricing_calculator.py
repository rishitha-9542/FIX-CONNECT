"""
FixConnect - Pricing & Labor Rate Card Calculator Test Suite
Tests standard labor rate cards, refrigerant gram costing, night emergency surcharge,
GST 18% (SAC 998717) calculations, and 30-Day Free Revisit Guarantee zeroing.
"""

import pytest
from datetime import datetime
from backend.services.pricing_calculator_service import (
    PricingCalculatorService,
    pricing_calculator_service
)


class TestPricingCalculatorService:

    @pytest.fixture
    def service(self):
        return PricingCalculatorService()

    def test_refrigerant_cost_calculation(self, service):
        # 500g of R32 gas at Rs 1.20/g
        res = service.calculate_refrigerant_cost("R32", 500)
        assert res["gas_type"] == "R32"
        assert res["base_cost"] == 600.0
        assert res["gst_rate_percent"] == 18
        assert res["gst_amount"] == 108.0
        assert res["total_gas_cost"] == 708.0

    def test_night_emergency_surge_active(self, service):
        # Test night shift at 22:30
        night_dt = datetime(2026, 9, 6, 22, 30)
        res = service.check_night_emergency_surge(night_dt)
        assert res["is_night_shift"] is True
        assert res["emergency_surcharge"] == 200.0

    def test_night_emergency_surge_inactive(self, service):
        # Test daylight hours at 14:15
        day_dt = datetime(2026, 9, 6, 14, 15)
        res = service.check_night_emergency_surge(day_dt)
        assert res["is_night_shift"] is False
        assert res["emergency_surcharge"] == 0.0

    def test_compute_service_quotation_standard(self, service):
        # Daylight routine wash with no spare parts
        day_dt = datetime(2026, 9, 6, 11, 0)
        res = service.compute_service_quotation(
            category="AIR_CONDITIONER",
            repair_code="ROUTINE_WASH_SERVICE",
            parts_cost=0.0,
            is_repeat_warranty_visit=False,
            request_dt=day_dt
        )
        assert res["category"] == "AIR_CONDITIONER"
        assert res["sac_code"] == "998717"
        assert res["is_warranty_revisit"] is False
        assert res["breakdown"]["labor_charges"] == 499.0
        assert res["breakdown"]["night_emergency_surge"] == 0.0
        assert res["breakdown"]["subtotal_taxable"] == 499.0

        # GST: 9% CGST + 9% SGST
        expected_cgst = round(499.0 * 0.09, 2)
        expected_sgst = round(499.0 * 0.09, 2)
        assert res["breakdown"]["cgst_9_percent"] == expected_cgst
        assert res["breakdown"]["sgst_9_percent"] == expected_sgst
        assert res["breakdown"]["grand_total"] == round(499.0 + expected_cgst + expected_sgst, 2)

    def test_compute_service_quotation_with_refrigerant_and_parts(self, service):
        day_dt = datetime(2026, 9, 6, 12, 0)
        res = service.compute_service_quotation(
            category="AIR_CONDITIONER",
            repair_code="REFRIGERANT_RECHARGE",
            parts_cost=350.0,  # Flare nut and filter drier
            refrigerant_gas="R410A",
            refrigerant_grams=600.0,  # 600g * 1.45 = 870
            is_repeat_warranty_visit=False,
            request_dt=day_dt
        )
        labor = 1200.0
        gas = 870.0
        parts = 350.0
        taxable = labor + gas + parts
        assert res["breakdown"]["labor_charges"] == labor
        assert res["breakdown"]["parts_materials_cost"] == parts
        assert res["breakdown"]["refrigerant_gas_cost"] == gas
        assert res["breakdown"]["subtotal_taxable"] == taxable

    def test_compute_service_quotation_30_day_warranty_guarantee(self, service):
        # Under 30-Day Warranty Revisit, labor and diagnostic fees are strictly Rs 0.00!
        res = service.compute_service_quotation(
            category="REFRIGERATOR",
            repair_code="DEFROST_HEATER_REPAIR",
            parts_cost=0.0,
            is_repeat_warranty_visit=True
        )
        assert res["is_warranty_revisit"] is True
        assert res["breakdown"]["labor_charges"] == 0.0
        assert res["breakdown"]["night_emergency_surge"] == 0.0
        assert res["breakdown"]["subtotal_taxable"] == 0.0
        assert res["breakdown"]["total_gst_18_percent"] == 0.0
        assert res["breakdown"]["grand_total"] == 0.0
        assert "100% Free Labor" in res["notes"]
