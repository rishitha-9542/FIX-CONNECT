"""
Unit tests for Dynamic Pricing Rules & Quote Simulator (Domain 39).
"""

import pytest
from backend.domains.dynamic_pricing_rules.pricing_engine import (
    BOOKING_FEE_INVARIANT_INR,
    DOORSTEP_INSPECTION_CAP_INR,
    evaluate_quote_breakdown,
)
from backend.domains.dynamic_pricing_rules.validators import PricingRuleError, validate_rule_payload


def test_quote_breakdown_caps_inspection_and_applies_surge_override():
    res = evaluate_quote_breakdown(
        base_labor_inr=1000.0,
        requested_inspection_inr=399.0,
        rule_multiplier=1.6,
        rule_flat_rebate_inr=50.0,
        rule_max_inspection_inr=199.0,
        surge_override_cap=1.2,
        voucher_discount_pct=10.0,
        voucher_max_discount_inr=150.0,
        voucher_min_labor_inr=500.0,
    )
    assert res['booking_fee_inr'] == BOOKING_FEE_INVARIANT_INR == 0.0
    assert res['inspection_fee_inr'] == DOORSTEP_INSPECTION_CAP_INR == 199.0
    assert res['applied_multiplier'] == 1.2
    # 1000 * 1.2 = 1200; voucher 10% = 120 + flat 50 = 170 rebate; net labor = 1030 + 199 = 1229
    assert res['rebate_inr'] == 170.0
    assert res['final_estimate_inr'] == 1229.0


def test_rule_validator_rejects_inspection_fee_over_199():
    with pytest.raises(PricingRuleError):
        validate_rule_payload({
            'zone_code': 'MUM-WEST',
            'device_category': 'WASHING_MACHINE',
            'max_inspection_fee_inr': 299.0,
        })
