"""
FIXCONNECT - Pure Customer Loyalty Calculation Engine
Reuses CustomerLoyaltyRewardsService.COIN_VALUE_INR and
CustomerLoyaltyRewardsService.MAX_REDEMPTION_PCT_PER_INVOICE without duplication.
"""

from decimal import Decimal, ROUND_FLOOR, ROUND_HALF_UP

from backend.domains.customer_loyalty.validators import (
    LoyaltyConflictError,
    LoyaltyValidationError,
    validate_tier,
)
from backend.services.customer_loyalty_rewards_service import CustomerLoyaltyRewardsService


TIER_ORDER = ('BRONZE', 'SILVER', 'GOLD', 'PLATINUM')

TIER_THRESHOLDS = {
    'BRONZE': 0,
    'SILVER': 500,
    'GOLD': 1500,
    'PLATINUM': 3500,
}

TIER_MULTIPLIERS = {
    'BRONZE': Decimal('1.00'),
    'SILVER': Decimal('1.25'),
    'GOLD': Decimal('1.50'),
    'PLATINUM': Decimal('2.00'),
}

TIER_UPGRADE_VOUCHERS = {
    'SILVER': {'discount_inr': Decimal('100.00'), 'min_order_inr': Decimal('499.00'), 'valid_days': 60},
    'GOLD': {'discount_inr': Decimal('250.00'), 'min_order_inr': Decimal('699.00'), 'valid_days': 90},
    'PLATINUM': {'discount_inr': Decimal('500.00'), 'min_order_inr': Decimal('999.00'), 'valid_days': 120},
}

BASE_EARN_RATE = Decimal('0.05')  # 5% of invoice value before tier multiplier
SIGNUP_BONUS_COINS = 100
REFERRER_BONUS_COINS = 150
REFEREE_BONUS_COINS = 100
BIRTHDAY_BONUS_COINS = 100
BIRTHDAY_VOUCHER_DISCOUNT_INR = Decimal('150.00')
BIRTHDAY_VOUCHER_MIN_ORDER_INR = Decimal('499.00')
BIRTHDAY_VOUCHER_VALID_DAYS = 30
COIN_VALIDITY_DAYS = 365


class LoyaltyEngine:
    """Pure, stateless loyalty rules & Decimal math engine."""

    @staticmethod
    def coin_value_inr() -> Decimal:
        return Decimal(str(CustomerLoyaltyRewardsService.COIN_VALUE_INR)).quantize(Decimal('0.01'))

    @staticmethod
    def max_redemption_pct() -> Decimal:
        return Decimal(str(CustomerLoyaltyRewardsService.MAX_REDEMPTION_PCT_PER_INVOICE)).quantize(Decimal('0.0001'))

    @staticmethod
    def resolve_tier(lifetime_earned_coins: int) -> str:
        lifetime = max(0, int(lifetime_earned_coins or 0))
        resolved = 'BRONZE'
        for tier in TIER_ORDER:
            if lifetime >= TIER_THRESHOLDS[tier]:
                resolved = tier
        return resolved

    @staticmethod
    def get_tier_multiplier(tier: str) -> Decimal:
        norm = validate_tier(tier)
        return TIER_MULTIPLIERS[norm]

    @staticmethod
    def compute_tier_progress(lifetime_earned_coins: int) -> dict:
        lifetime = max(0, int(lifetime_earned_coins or 0))
        current_tier = LoyaltyEngine.resolve_tier(lifetime)
        idx = TIER_ORDER.index(current_tier)
        next_tier = TIER_ORDER[idx + 1] if idx + 1 < len(TIER_ORDER) else None
        if next_tier is None:
            return {
                'current_tier': current_tier,
                'multiplier': float(TIER_MULTIPLIERS[current_tier]),
                'next_tier': None,
                'coins_to_next_tier': 0,
                'progress_pct': 100.0,
            }
        floor_coins = TIER_THRESHOLDS[current_tier]
        target_coins = TIER_THRESHOLDS[next_tier]
        span = max(1, target_coins - floor_coins)
        pct = min(100.0, round(((lifetime - floor_coins) / span) * 100.0, 2))
        return {
            'current_tier': current_tier,
            'multiplier': float(TIER_MULTIPLIERS[current_tier]),
            'next_tier': next_tier,
            'coins_to_next_tier': max(0, target_coins - lifetime),
            'progress_pct': pct,
        }

    @staticmethod
    def calculate_booking_earn(invoice_amount_inr: Decimal, tier: str) -> dict:
        if invoice_amount_inr <= Decimal('0.00'):
            raise LoyaltyValidationError("invoice_amount_inr must be greater than 0.00.")
        multiplier = LoyaltyEngine.get_tier_multiplier(tier)
        coin_val = LoyaltyEngine.coin_value_inr()
        raw_base_coins = (invoice_amount_inr * BASE_EARN_RATE) / coin_val
        base_coins = max(1, int(raw_base_coins.quantize(Decimal('1'), rounding=ROUND_HALF_UP)))
        if invoice_amount_inr >= Decimal('200.00'):
            base_coins = max(10, base_coins)
        earned_coins = max(1, int((Decimal(base_coins) * multiplier).quantize(Decimal('1'), rounding=ROUND_HALF_UP)))
        return {
            'invoice_amount_inr': invoice_amount_inr.quantize(Decimal('0.01')),
            'tier': validate_tier(tier),
            'multiplier': multiplier,
            'base_coins': base_coins,
            'earned_coins': earned_coins,
        }

    @staticmethod
    def calculate_redemption(
        invoice_amount_inr: Decimal,
        wallet_balance: int,
        requested_coins: int,
        voucher_discount_inr: Decimal = Decimal('0.00'),
        enforce_cap: bool = True,
    ) -> dict:
        if invoice_amount_inr <= Decimal('0.00'):
            raise LoyaltyValidationError("invoice_amount_inr must be greater than 0.00.")

        coin_val = LoyaltyEngine.coin_value_inr()
        max_pct = LoyaltyEngine.max_redemption_pct()
        max_coin_discount_inr = (invoice_amount_inr * max_pct).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        max_allowed_coins = int((max_coin_discount_inr / coin_val).to_integral_value(rounding=ROUND_FLOOR))

        req = int(requested_coins or 0)
        bal = max(0, int(wallet_balance or 0))
        if req < 0:
            raise LoyaltyValidationError("coins_to_redeem cannot be negative.")
        if req > bal:
            raise LoyaltyConflictError(
                f"Insufficient coin balance: requested {req} coins, available {bal} coins."
            )
        if enforce_cap and req > max_allowed_coins:
            cap_pct_display = int((max_pct * Decimal('100')).quantize(Decimal('1')))
            raise LoyaltyValidationError(
                f"Requested {req} coins exceeds the maximum {cap_pct_display}% invoice coin redemption cap "
                f"({max_allowed_coins} coins / Rs {max_coin_discount_inr})."
            )

        coins_redeemed = req if enforce_cap else min(req, max_allowed_coins, bal)
        coin_discount_inr = (Decimal(coins_redeemed) * coin_val).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        v_disc = max(Decimal('0.00'), voucher_discount_inr.quantize(Decimal('0.01')))
        total_discount_inr = min(invoice_amount_inr, v_disc + coin_discount_inr).quantize(Decimal('0.01'))
        net_payable_inr = max(Decimal('0.00'), (invoice_amount_inr - total_discount_inr).quantize(Decimal('0.01')))

        return {
            'original_invoice_inr': invoice_amount_inr.quantize(Decimal('0.01')),
            'max_allowed_coins': max_allowed_coins,
            'max_coin_discount_inr': max_coin_discount_inr,
            'coins_redeemed': coins_redeemed,
            'coin_discount_inr': coin_discount_inr,
            'voucher_discount_inr': v_disc,
            'total_discount_inr': total_discount_inr,
            'net_payable_inr': net_payable_inr,
            'remaining_coin_balance': bal - coins_redeemed,
        }

    @staticmethod
    def calculate_voucher_discount(
        invoice_amount_inr: Decimal,
        voucher_discount_inr: Decimal,
        min_order_inr: Decimal,
    ) -> Decimal:
        if invoice_amount_inr < min_order_inr:
            raise LoyaltyValidationError(
                f"Invoice amount Rs {invoice_amount_inr} is below voucher minimum order Rs {min_order_inr}."
            )
        return min(invoice_amount_inr, voucher_discount_inr).quantize(Decimal('0.01'))
