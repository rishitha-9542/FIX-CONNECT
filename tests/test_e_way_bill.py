"""
FixConnect - E-Way Bill & Consignment Dispatch Test Suite
Tests NIC-compliant JSON generation, statutory Rs. 50,000 threshold checks,
validity period calculation (1 day per 200 km), and expiry verification.
"""

import pytest
from backend.services.e_way_bill_service import (
    EWayBillService,
    eway_bill_service
)


class TestEWayBillService:

    @pytest.fixture
    def service(self):
        return EWayBillService()

    def test_calculate_validity_period_regular(self, service):
        # 35 km -> 1 day
        assert service.calculate_validity_period_days(35.0) == 1
        # 250 km -> 2 days (200 km + 50 km part thereof)
        assert service.calculate_validity_period_days(250.0) == 2
        # 400 km -> 2 days
        assert service.calculate_validity_period_days(400.0) == 2
        # 405 km -> 3 days
        assert service.calculate_validity_period_days(405.0) == 3

    def test_calculate_validity_period_over_dimensional(self, service):
        # 35 km at 20 km/day -> 2 days
        assert service.calculate_validity_period_days(35.0, is_over_dimensional_cargo=True) == 2

    def test_generate_eway_bill_over_threshold(self, service):
        items = [
            {"name": "Rotary Inverter Compressor 1.5T", "hsn_code": "841430", "quantity": 10, "unit_price": 5500.0}
        ]
        # Taxable: 55,000, 18% GST: 9,900 -> Total: 64,900 (> 50,000 threshold)
        bill = service.generate_eway_bill(
            eway_bill_no="EWB-37-2026-99120",
            consignor_gstin="37AAFCE1209A1ZB",
            consignor_name="FixConnect Auto Nagar Hub",
            consignor_pincode="520007",
            consignee_gstin="37AAFCE1209A1ZB",
            consignee_name="FixConnect Governorpet Depot",
            consignee_pincode="520002",
            invoice_no="INV-WH-2026-001",
            invoice_date_str="2026-09-06",
            item_list=items,
            vehicle_number="AP 16 TE 4821",
            transporter_id="TRANS_VJA_01",
            approximate_distance_km=28.0
        )

        assert bill["eway_bill_no"] == "EWB-37-2026-99120"
        assert bill["is_mandatory"] is True
        assert bill["status"] == "ACTIVE_GENERATED"
        assert bill["validity_days"] == 1
        assert bill["part_a"]["total_taxable_amount"] == 55000.0
        assert bill["part_a"]["total_invoice_amount"] == 64900.0

    def test_verify_eway_bill_active(self, service):
        items = [{"name": "Capacitors", "hsn_code": "853225", "quantity": 50, "unit_price": 400.0}]
        service.generate_eway_bill(
            eway_bill_no="EWB-37-2026-VERIFY",
            consignor_gstin="37AAFCE1209A1ZB",
            consignor_name="Auto Nagar Hub",
            consignor_pincode="520007",
            consignee_gstin="37AAFCE1209A1ZB",
            consignee_name="One Town Hub",
            consignee_pincode="520001",
            invoice_no="INV-02",
            invoice_date_str="2026-09-06",
            item_list=items,
            vehicle_number="AP 16 TE 4821",
            transporter_id="TRANS_VJA_01"
        )

        res = service.verify_eway_bill_active("EWB-37-2026-VERIFY")
        assert res["valid"] is True
        assert res["status"] == "ACTIVE"
