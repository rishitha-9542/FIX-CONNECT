"""
Unit tests for Customer Loyalty Engine & Validators (`customer_loyalty`).
"""

from decimal import Decimal
import pytest

from backend.domains.customer_loyalty import loyalty_engine as engine_module
from backend.domains.customer_loyalty.loyalty_engine import LoyaltyEngine
from backend.domains.customer_loyalty.validators import (
    LoyaltyConflictError,
    LoyaltyValidationError,
    parse_money,
    validate_birth_month,
    validate_booking_ref,
    validate_referral_code,
)
from backend.services.customer_loyalty_rewards_service import CustomerLoyaltyRewardsService


def test_reuses_shared_loyalty_constants_without_duplication():
    # Constants must be sourced directly from CustomerLoyaltyRewardsService
    assert not hasattr(engine_module, 'COIN_VALUE_INR')
    assert not hasattr(engine_module, 'MAX_REDEMPTION_PCT_PER_INVOICE')
    assert LoyaltyEngine.coin_value_inr() == Decimal(str(CustomerLoyaltyRewardsService.COIN_VALUE_INR)).quantize(Decimal('0.01'))
    assert LoyaltyEngine.max_redemption_pct() == Decimal(str(CustomerLoyaltyRewardsService.MAX_REDEMPTION_PCT_PER_INVOICE)).quantize(Decimal('0.0001'))


def test_tier_resolution_and_multipliers():
    assert LoyaltyEngine.resolve_tier(0) == 'BRONZE'
    assert LoyaltyEngine.resolve_tier(499) == 'BRONZE'
    assert LoyaltyEngine.resolve_tier(500) == 'SILVER'
    assert LoyaltyEngine.resolve_tier(1499) == 'SILVER'
    assert LoyaltyEngine.resolve_tier(1500) == 'GOLD'
    assert LoyaltyEngine.resolve_tier(3499) == 'GOLD'
    assert LoyaltyEngine.resolve_tier(3500) == 'PLATINUM'

    assert LoyaltyEngine.get_tier_multiplier('BRONZE') == Decimal('1.00')
    assert LoyaltyEngine.get_tier_multiplier('SILVER') == Decimal('1.25')
    assert LoyaltyEngine.get_tier_multiplier('GOLD') == Decimal('1.50')
    assert LoyaltyEngine.get_tier_multiplier('PLATINUM') == Decimal('2.00')

    progress = LoyaltyEngine.compute_tier_progress(1000)
    assert progress['current_tier'] == 'SILVER'
    assert progress['next_tier'] == 'GOLD'
    assert progress['coins_to_next_tier'] == 500
    assert progress['progress_pct'] == 50.0


def test_booking_earn_calculation_across_tiers():
    # Rs 2000 * 5% = 100 base coins
    bronze = LoyaltyEngine.calculate_booking_earn(Decimal('2000.00'), 'BRONZE')
    silver = LoyaltyEngine.calculate_booking_earn(Decimal('2000.00'), 'SILVER')
    gold = LoyaltyEngine.calculate_booking_earn(Decimal('2000.00'), 'GOLD')
    platinum = LoyaltyEngine.calculate_booking_earn(Decimal('2000.00'), 'PLATINUM')

    assert bronze['base_coins'] == 100
    assert bronze['earned_coins'] == 100
    assert silver['earned_coins'] == 125
    assert gold['earned_coins'] == 150
    assert platinum['earned_coins'] == 200


def test_redemption_enforces_20_percent_cap_and_balance():
    # Rs 1000 invoice -> max 20% = 200 coins
    ok = LoyaltyEngine.calculate_redemption(
        invoice_amount_inr=Decimal('1000.00'),
        wallet_balance=500,
        requested_coins=200,
        voucher_discount_inr=Decimal('150.00'),
    )
    assert ok['max_allowed_coins'] == 200
    assert ok['coins_redeemed'] == 200
    assert ok['coin_discount_inr'] == Decimal('200.00')
    assert ok['total_discount_inr'] == Decimal('350.00')
    assert ok['net_payable_inr'] == Decimal('650.00')
    assert ok['remaining_coin_balance'] == 300

    # Exceeds 20% cap -> 400 validation error
    with pytest.raises(LoyaltyValidationError):
        LoyaltyEngine.calculate_redemption(
            invoice_amount_inr=Decimal('1000.00'),
            wallet_balance=500,
            requested_coins=201,
        )

    # Insufficient balance -> 409 conflict error
    with pytest.raises(LoyaltyConflictError):
        LoyaltyEngine.calculate_redemption(
            invoice_amount_inr=Decimal('2000.00'),
            wallet_balance=100,
            requested_coins=150,
        )


def test_validators_reject_invalid_inputs():
    with pytest.raises(LoyaltyValidationError):
        validate_birth_month(13)
    with pytest.raises(LoyaltyValidationError):
        validate_birth_month(0)
    assert validate_birth_month('5') == 5

    with pytest.raises(LoyaltyValidationError):
        validate_referral_code('ab')
    assert validate_referral_code(' fix0001ab ') == 'FIX0001AB'

    with pytest.raises(LoyaltyValidationError):
        parse_money('-10', 'invoice_amount_inr')
    assert parse_money('500.5', 'invoice_amount_inr') == Decimal('500.50')

    with pytest.raises(LoyaltyValidationError):
        validate_booking_ref('', required=True)
    assert validate_booking_ref('BK-1001', required=True) == 'BK-1001'
