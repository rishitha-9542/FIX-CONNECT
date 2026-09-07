"""
FixConnect - Customer Loyalty Rewards & Coins Test Suite
Tests FixConnect Coin awards (5% cashback), tier advancement,
promotional coupon validation, and coin redemption limits.
"""

import pytest
from backend.services.customer_loyalty_rewards_service import (
    CustomerLoyaltyRewardsService,
    customer_loyalty_service
)


class TestCustomerLoyaltyRewardsService:

    @pytest.fixture
    def service(self):
        return CustomerLoyaltyRewardsService()

    def test_signup_bonus_wallet_creation(self, service):
        wallet = service.get_or_create_wallet(customer_id=901)
        assert wallet["coin_balance"] == 100
        assert wallet["tier"] == "BRONZE"

    def test_award_service_completion_coins(self, service):
        # 5% of Rs 1000 = 50 coins
        res = service.award_service_completion_coins(customer_id=902, invoice_amount=1000.0)
        assert res["coins_awarded"] == 50
        assert res["new_balance"] == 150  # 100 signup + 50 earned

    def test_apply_coupon_discount(self, service):
        # FIXVJA100: Flat Rs 100 off on order >= 499
        res = service.apply_coupon_and_coins(
            customer_id=903,
            invoice_total=899.0,
            coupon_code="FIXVJA100",
            coins_to_redeem=0
        )
        assert res["coupon_discount"] == 100.0
        assert res["net_payable_amount"] == 799.0

    def test_apply_coins_redemption_with_cap(self, service):
        # Customer has 100 coins. Invoice is 500.
        # Max allowed redemption = 20% of 500 = Rs 100 (100 coins)
        res = service.apply_coupon_and_coins(
            customer_id=904,
            invoice_total=500.0,
            coupon_code=None,
            coins_to_redeem=100
        )
        assert res["coins_redeemed"] == 100
        assert res["coin_discount_inr"] == 100.0
        assert res["net_payable_amount"] == 400.0
        assert res["remaining_coin_balance"] == 0
