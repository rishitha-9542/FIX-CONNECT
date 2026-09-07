"""
FIXCONNECT - Enterprise Core Services Test Suite
Verifies PricingService, SettlementService, SlaMonitorService, and CustomerRetentionService.
STRICT ZERO EXTERNAL API DEPENDENCIES.
"""

import pytest
from backend.services.pricing_service import PricingService, LaborComplexity
from backend.services.settlement_service import SettlementService, PayoutStatus
from backend.services.sla_monitor_service import SlaMonitorService
from backend.services.customer_retention_service import CustomerRetentionService


def test_pricing_service_zero_booking_fee_and_fixed_inspection():
    # 1. Booking fee MUST be strictly ₹0
    assert PricingService.get_booking_fee() == 0.00

    # 2. Doorstep inspection fee MUST be strictly ₹199
    assert PricingService.get_standard_inspection_fee() == 199.00

    # 3. Calculate full estimate with parts
    estimate = PricingService.calculate_repair_estimate(
        category="Washing Machine",
        complexity=LaborComplexity.MODERATE,
        parts=[{"price": 750.0, "quantity": 1}],
        discount_code="FIRST50"
    )

    assert estimate["booking_fee"] == 0.00
    assert estimate["inspection_fee"] == 199.00
    assert estimate["labor_charge"] == 450.00
    assert estimate["parts_subtotal"] == 750.00
    assert estimate["discount_applied"] == 50.00
    assert estimate["cgst_9_percent"] > 0
    assert estimate["sgst_9_percent"] > 0
    assert estimate["grand_total"] > 0


def test_settlement_service_payout_splits():
    # Test Full Repair (85% tech, 15% platform, 1% TDS)
    st_full = SettlementService.record_booking_completion(
        booking_id="BK-ST-001",
        technician_id=4,
        gross_amount=2000.0,
        is_deferred=False
    )
    assert st_full["technician_share"] == 1700.0  # 85% of 2000
    assert st_full["platform_commission_15"] == 300.0  # 15% of 2000
    assert st_full["tds_withheld_1_percent"] == 17.0   # 1% of 1700
    assert st_full["net_payout_amount"] == 1683.0

    # Test Deferred Repair (Technician keeps 100% of the ₹199 inspection fee)
    st_def = SettlementService.record_booking_completion(
        booking_id="BK-ST-002",
        technician_id=4,
        gross_amount=199.0,
        is_deferred=True
    )
    assert st_def["technician_share"] == 199.0
    assert st_def["platform_commission_15"] == 0.0
    assert st_def["tds_withheld_1_percent"] == 1.99
    assert st_def["net_payout_amount"] == 197.01

    # Statement check
    statement = SettlementService.get_technician_statement(4)
    assert statement["total_settlements"] >= 2
    assert statement["gross_billings_inr"] >= 2199.0


def test_sla_monitor_unannounced_delay_penalties():
    # Minor delay (<=15 min) -> No penalty
    minor = SlaMonitorService.record_delay(
        booking_id="BK-SLA-01",
        technician_id=5,
        customer_id=1,
        delay_minutes=10,
        reason="Heavy signal wait at Benz Circle"
    )
    assert minor["is_sla_breach"] is False
    assert minor["penalty_applied"] == 0
    assert minor["customer_voucher_issued"] == 0.0

    # Major delay (>15 min) -> 3 points penalty + ₹50 customer voucher
    major = SlaMonitorService.record_delay(
        booking_id="BK-SLA-02",
        technician_id=5,
        customer_id=1,
        delay_minutes=25,
        reason="Unscheduled puncture"
    )
    assert major["is_sla_breach"] is True
    assert major["penalty_applied"] == 3
    assert major["customer_voucher_issued"] == 50.0


def test_customer_retention_maintenance_cycles():
    # Check Washing Machine cycle (90 days)
    recent = CustomerRetentionService.get_recommended_maintenance(
        appliance_category="Washing Machine",
        last_serviced_date="2026-08-01"
    )
    assert recent["recommended_cycle_days"] == 90
    assert "₹199 fixed doorstep visit" in recent["suggested_action"]
