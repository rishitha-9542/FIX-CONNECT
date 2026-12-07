"""
Unit tests for AMC pricing/GST/prorated cancellation refunds, preventive visit scheduling,
SLA breach credit calculation, and tier/serial/pincode validators.
"""

from datetime import date, timedelta
from decimal import Decimal
import types

import pytest

from backend.domains.amc_contracts.pricing_proration import (
    calculate_prorated_cancellation_refund,
    calculate_quote,
)
from backend.domains.amc_contracts.schedule_generator import (
    evaluate_sla_breach_credit,
    generate_visit_schedule,
)
from backend.domains.amc_contracts.validators import (
    AMCValidationError,
    validate_plan_payload,
)


def test_amc_quote_multi_unit_discount_and_cgst_sgst_split():
    # 5 units @ Rs 1000 => 10% multi-unit discount => taxable 4500 => GST 18% = 810 (405 + 405) => 5310.00
    q = calculate_quote(base_price="1000.00", gst_rate_pct="18.00", unit_count=5)
    assert q["gross_amount"] == Decimal("5000.00")
    assert q["multi_unit_discount"] == Decimal("500.00")
    assert q["taxable_amount"] == Decimal("4500.00")
    assert q["cgst_amount"] == Decimal("405.00")
    assert q["sgst_amount"] == Decimal("405.00")
    assert q["total_payable"] == Decimal("5310.00")


def test_prorated_cancellation_refund_accounts_for_consumed_visits():
    start = date(2026, 1, 1)
    end = date(2026, 12, 31)  # 364 days
    # Zero days elapsed & 0 visits used -> 100% refund with zero fee
    sub_cool = types.SimpleNamespace(
        start_date=start,
        end_date=end,
        total_paid=Decimal("1180.00"),
        gst_paid=Decimal("180.00"),
        visits_total=4,
        visits_remaining=4,
    )
    cool_refund = calculate_prorated_cancellation_refund(sub_cool, as_of_date=start)
    assert cool_refund["total_refund"] == Decimal("1180.00")
    assert cool_refund["cancellation_fee"] == Decimal("0.00")

    # Early in term (30 days elapsed) BUT 3 of 4 visits already consumed ->
    # visit-based remaining taxable value is only Rs 250.00 minus 5% fee = 237.50 + GST = 280.25
    sub_used = types.SimpleNamespace(
        start_date=start,
        end_date=end,
        total_paid=Decimal("1180.00"),
        gst_paid=Decimal("180.00"),
        visits_total=4,
        visits_remaining=1,
    )
    used_refund = calculate_prorated_cancellation_refund(sub_used, as_of_date=date(2026, 1, 31))
    assert used_refund["visit_based_remaining_value"] == Decimal("250.00")
    assert used_refund["net_taxable_refund"] == Decimal("237.50")
    assert used_refund["total_refund"] == Decimal("280.25")


def test_preventive_visit_schedule_and_sla_breach_credit():
    start = date(2026, 1, 1)
    end = date(2026, 12, 31)
    schedule = generate_visit_schedule(start, end, "QUARTERLY", 4)
    assert len(schedule) == 4
    dates = [v["scheduled_date"] for v in schedule]
    assert len(set(dates)) == 4
    assert all(start <= d <= end for d in dates)

    plan = types.SimpleNamespace(priority_sla_hours=12)
    sub = types.SimpleNamespace(
        status="ACTIVE",
        plan=plan,
        visits_total=4,
        total_paid=Decimal("4720.00"),
        gst_paid=Decimal("720.00"),
    )
    visit = types.SimpleNamespace(status="COMPLETED")
    # Taxable paid = 4000 => per visit = 1000 => 10% credit = 100.00 when delay > 12h
    credit = evaluate_sla_breach_credit(sub, visit, dispatch_delay_hours=20)
    assert credit["eligible"] is True
    assert credit["breach_hours"] == 8
    assert credit["credit_amount"] == Decimal("100.00")


def test_plan_tier_frequency_and_parts_discount_guards():
    # SILVER does not allow MONTHLY frequency
    with pytest.raises(AMCValidationError):
        validate_plan_payload({
            "plan_code": "SIL-MONTHLY-12",
            "name": "Bad Silver Monthly",
            "tier": "SILVER",
            "device_category": "RO_PURIFIER",
            "duration_months": 12,
            "included_visits": 12,
            "visit_frequency": "MONTHLY",
            "base_price": "2400.00",
        })

    # SILVER parts discount capped at 15%
    with pytest.raises(AMCValidationError):
        validate_plan_payload({
            "plan_code": "SIL-QTR-12",
            "name": "Silver Too Much Discount",
            "tier": "SILVER",
            "device_category": "RO_PURIFIER",
            "duration_months": 12,
            "included_visits": 4,
            "visit_frequency": "QUARTERLY",
            "base_price": "2400.00",
            "parts_discount_pct": "25.00",
        })
