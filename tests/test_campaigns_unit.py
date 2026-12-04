"""
Unit tests for referral_campaigns deterministic engine, loyalty coupon mapping,
analytics aggregation, and domain validators.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import pytest

from backend.services.customer_loyalty_rewards_service import CustomerLoyaltyRewardsService
from backend.domains.referral_campaigns.campaign_engine import (
    build_campaign_spec_from_loyalty_coupon,
    compute_campaign_analytics,
    evaluate_campaign_quote,
    is_campaign_exhausted,
)
from backend.domains.referral_campaigns.validators import (
    CampaignStateError,
    CampaignValidationError,
    validate_campaign_payload,
    validate_code,
    validate_status_transition,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _sample_campaign(**overrides) -> dict:
    now = _utcnow()
    base = {
        'id': 1,
        'campaign_code': 'SUMMER_AC_2026',
        'channel': 'FESTIVAL_SEASON',
        'discount_type': 'PERCENTAGE',
        'discount_value': Decimal('15.00'),
        'max_discount_inr': Decimal('250.00'),
        'min_order_inr': Decimal('500.00'),
        'allowed_cities': ['Vijayawada', 'Guntur'],
        'allowed_categories': ['Air Conditioner'],
        'total_budget_inr': Decimal('1000.00'),
        'consumed_budget_inr': Decimal('0.00'),
        'max_global_uses': 10,
        'current_global_uses': 0,
        'max_uses_per_customer': 2,
        'valid_from': now - timedelta(days=1),
        'valid_to': now + timedelta(days=10),
        'status': 'ACTIVE',
    }
    base.update(overrides)
    return base


def test_loyalty_coupon_translation_without_duplication():
    specs = {
        code: build_campaign_spec_from_loyalty_coupon(code, info)
        for code, info in CustomerLoyaltyRewardsService.ACTIVE_COUPONS.items()
    }
    assert set(specs.keys()) == set(CustomerLoyaltyRewardsService.ACTIVE_COUPONS.keys())
    assert specs['FIXVJA100']['discount_type'] == 'FLAT_INR'
    assert specs['FIXVJA100']['discount_value'] == Decimal('100.00')
    assert specs['FIXVJA100']['min_order_inr'] == Decimal('499.00')

    assert specs['COOLSUMMER10']['discount_type'] == 'PERCENTAGE'
    assert specs['COOLSUMMER10']['discount_value'] == Decimal('10.00')
    assert specs['COOLSUMMER10']['max_discount_inr'] == Decimal('250.00')
    assert specs['COOLSUMMER10']['channel'] == 'FESTIVAL_SEASON'


def test_percentage_discount_cap_and_rounding():
    cmp = _sample_campaign()
    # 15% of 1000 = 150.00 (< 250 cap)
    q1 = evaluate_campaign_quote(
        cmp,
        order_amount_inr=Decimal('1000.00'),
        city='vijayawada',
        appliance_category='air conditioner',
    )
    assert q1['eligible'] is True
    assert q1['discount_inr'] == Decimal('150.00')
    assert q1['net_payable_inr'] == Decimal('850.00')
    assert q1['will_exhaust_campaign'] is False

    # 15% of 3000 = 450.00 -> capped at max_discount_inr = 250.00
    q2 = evaluate_campaign_quote(
        cmp,
        order_amount_inr=Decimal('3000.00'),
        city='Guntur',
        appliance_category='Air Conditioner',
    )
    assert q2['eligible'] is True
    assert q2['discount_inr'] == Decimal('250.00')
    assert q2['net_payable_inr'] == Decimal('2750.00')


def test_budget_truncation_and_auto_exhaustion_signals():
    # Remaining budget is 80.00, flat discount is 150.00 -> caps at 80.00 and triggers exhaustion
    cmp = _sample_campaign(
        discount_type='FLAT_INR',
        discount_value=Decimal('150.00'),
        max_discount_inr=Decimal('150.00'),
        total_budget_inr=Decimal('1000.00'),
        consumed_budget_inr=Decimal('920.00'),
        allowed_cities=[],
        allowed_categories=[],
    )
    q = evaluate_campaign_quote(cmp, order_amount_inr=Decimal('800.00'))
    assert q['eligible'] is True
    assert q['discount_inr'] == Decimal('80.00')
    assert q['net_payable_inr'] == Decimal('720.00')
    assert q['budget_capped'] is True
    assert q['post_redemption_remaining_budget_inr'] == Decimal('0.00')
    assert q['will_exhaust_campaign'] is True

    # Global uses reaching max_global_uses on next redemption also flags exhaustion
    cmp_uses = _sample_campaign(
        discount_type='FLAT_INR',
        discount_value=Decimal('50.00'),
        max_global_uses=5,
        current_global_uses=4,
        allowed_cities=[],
        allowed_categories=[],
    )
    q_last = evaluate_campaign_quote(cmp_uses, order_amount_inr=Decimal('600.00'))
    assert q_last['eligible'] is True
    assert q_last['will_exhaust_campaign'] is True

    assert is_campaign_exhausted({**cmp, 'consumed_budget_inr': Decimal('1000.00')}) is True
    assert is_campaign_exhausted({**cmp_uses, 'current_global_uses': 5}) is True


def test_eligibility_rejection_reasons():
    now = _utcnow()
    cmp = _sample_campaign()

    assert evaluate_campaign_quote(
        cmp, Decimal('1000.00'), city='Vijayawada', appliance_category='Air Conditioner',
        coupon={'active': False},
    )['reason_code'] == 'COUPON_INACTIVE'

    assert evaluate_campaign_quote(
        {**cmp, 'status': 'PAUSED'}, Decimal('1000.00'), city='Vijayawada', appliance_category='Air Conditioner',
    )['reason_code'] == 'CAMPAIGN_NOT_ACTIVE'

    assert evaluate_campaign_quote(
        {**cmp, 'valid_from': now + timedelta(hours=2)}, Decimal('1000.00'),
        city='Vijayawada', appliance_category='Air Conditioner', now=now,
    )['reason_code'] == 'CAMPAIGN_NOT_STARTED'

    assert evaluate_campaign_quote(
        {**cmp, 'valid_to': now - timedelta(minutes=1)}, Decimal('1000.00'),
        city='Vijayawada', appliance_category='Air Conditioner', now=now,
    )['reason_code'] == 'CAMPAIGN_EXPIRED'

    assert evaluate_campaign_quote(
        {**cmp, 'current_global_uses': 10}, Decimal('1000.00'),
        city='Vijayawada', appliance_category='Air Conditioner',
    )['reason_code'] == 'GLOBAL_USAGE_CAP_REACHED'

    assert evaluate_campaign_quote(
        cmp, Decimal('1000.00'), customer_uses_count=2,
        city='Vijayawada', appliance_category='Air Conditioner',
    )['reason_code'] == 'CUSTOMER_USAGE_CAP_REACHED'

    assert evaluate_campaign_quote(
        {**cmp, 'consumed_budget_inr': Decimal('1000.00')}, Decimal('1000.00'),
        city='Vijayawada', appliance_category='Air Conditioner',
    )['reason_code'] == 'BUDGET_DEPLETED'

    assert evaluate_campaign_quote(
        cmp, Decimal('1000.00'), city='Hyderabad', appliance_category='Air Conditioner',
    )['reason_code'] == 'CITY_NOT_ELIGIBLE'

    assert evaluate_campaign_quote(
        cmp, Decimal('1000.00'), city='Vijayawada', appliance_category='Microwave',
    )['reason_code'] == 'CATEGORY_NOT_ELIGIBLE'

    assert evaluate_campaign_quote(
        cmp, Decimal('499.99'), city='Vijayawada', appliance_category='Air Conditioner',
    )['reason_code'] == 'MIN_ORDER_NOT_MET'


def test_analytics_aggregation_and_validators():
    campaigns = [
        _sample_campaign(id=1, channel='FESTIVAL_SEASON', total_budget_inr=Decimal('1000.00'), consumed_budget_inr=Decimal('250.00'), status='ACTIVE'),
        _sample_campaign(id=2, campaign_code='GEO_VJA', channel='GEO_TARGETED', total_budget_inr=Decimal('500.00'), consumed_budget_inr=Decimal('500.00'), status='EXHAUSTED'),
    ]
    redemptions = [
        {'campaign_id': 1, 'coupon_code': 'FEST15', 'order_amount_inr': Decimal('2000.00'), 'discount_applied_inr': Decimal('250.00')},
        {'campaign_id': 2, 'coupon_code': 'VJA500', 'order_amount_inr': Decimal('2500.00'), 'discount_applied_inr': Decimal('500.00')},
    ]
    summary = compute_campaign_analytics(campaigns, redemptions)
    assert summary['total_campaigns'] == 2
    assert summary['active_campaigns'] == 1
    assert summary['exhausted_campaigns'] == 1
    assert summary['total_budget_inr'] == 1500.0
    assert summary['consumed_budget_inr'] == 750.0
    assert summary['budget_utilization_pct'] == 50.0
    assert summary['gross_order_value_inr'] == 4500.0
    assert summary['total_discount_inr'] == 750.0
    assert summary['net_revenue_after_discount_inr'] == 3750.0
    assert len(summary['channel_breakdown']) == 2

    # Validators
    assert validate_code(' fix_vja-100 ') == 'FIX_VJA-100'
    with pytest.raises(CampaignValidationError):
        validate_code('x')

    with pytest.raises(CampaignValidationError):
        validate_campaign_payload({
            'campaign_code': 'BAD_PCT',
            'name': 'Over 100%',
            'channel': 'WINBACK',
            'discount_type': 'PERCENTAGE',
            'discount_value': '120.00',
            'total_budget_inr': '1000.00',
        })

    assert validate_status_transition('DRAFT', 'ACTIVE') == 'ACTIVE'
    with pytest.raises(CampaignStateError):
        validate_status_transition('EXPIRED', 'ACTIVE')
