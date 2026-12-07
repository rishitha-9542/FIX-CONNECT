"""
Unit tests for Customer Subscriptions engine & validators (Domain 38).
"""

import pytest
from backend.domains.customer_subscriptions.subscription_engine import (
    DOORSTEP_INSPECTION_CAP_INR,
    PLATFORM_BOOKING_FEE_INR,
    calculate_benefit_discount,
    next_dunning_step,
    plan_upgrade_proration,
)
from backend.domains.customer_subscriptions.validators import (
    SubscriptionDomainError,
    validate_plan_payload,
)


def test_inspection_waiver_honors_doorstep_cap_and_quota():
    assert PLATFORM_BOOKING_FEE_INR == 0.0
    assert DOORSTEP_INSPECTION_CAP_INR == 199.0

    waiver = calculate_benefit_discount(
        benefit_type='INSPECTION_FEE_WAIVER',
        base_amount_inr=250.0,
        inspections_used=1,
        free_inspections_quota=4,
        coverage_claimed_inr=199.0,
        annual_coverage_cap_inr=5000.0,
        labor_discount_pct=15.0,
    )
    assert waiver['eligible'] is True
    assert waiver['discount_inr'] == 199.0
    assert waiver['net_payable_inr'] == 0.0

    exhausted = calculate_benefit_discount(
        benefit_type='INSPECTION_FEE_WAIVER',
        base_amount_inr=199.0,
        inspections_used=4,
        free_inspections_quota=4,
        coverage_claimed_inr=796.0,
        annual_coverage_cap_inr=5000.0,
        labor_discount_pct=15.0,
    )
    assert exhausted['eligible'] is False
    assert exhausted['discount_inr'] == 0.0


def test_proration_and_dunning_progression():
    prorated = plan_upgrade_proration(
        current_price_inr=1000.0,
        new_price_inr=2000.0,
        days_remaining=182,
        total_cycle_days=365,
    )
    assert prorated['net_upgrade_payable_inr'] > 0

    step1 = next_dunning_step(0, '2026-12-07')
    assert step1 == {'exhausted': False, 'attempt_number': 1, 'channel': 'WHATSAPP', 'grace_until': '2026-12-10'}
    step4 = next_dunning_step(3, '2026-12-07')
    assert step4['exhausted'] is True


def test_plan_validator_rejects_invalid_discount():
    with pytest.raises(SubscriptionDomainError):
        validate_plan_payload({'plan_name': 'Bad', 'price_inr': 500, 'labor_discount_pct': 80})
