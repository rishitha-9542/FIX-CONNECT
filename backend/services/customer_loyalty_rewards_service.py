"""
FixConnect - Customer Loyalty Rewards, FixConnect Coins & Referral Credit Service
Manages customer retention rewards, FixConnect Coin balance ledgers (1 Coin = Rs 1.00),
promotional discount coupons, and referral credits for Andhra Pradesh consumers.
"""

from datetime import datetime, date, timedelta
from typing import Dict, List, Any, Optional, Tuple


class CustomerLoyaltyRewardsService:
    """
    Consumer Engagement & Loyalty Points Engine.
    Awards coins for completed bookings, reviews, and referrals; handles redemption.
    """

    # Coin Conversion Ratio
    COIN_VALUE_INR = 1.00  # 1 FixConnect Coin = Rs. 1.00
    MAX_REDEMPTION_PCT_PER_INVOICE = 0.20  # Max 20% of invoice can be paid via Coins

    ACTIVE_COUPONS = {
        "FIXVJA100": {"discount_inr": 100.0, "min_order_inr": 499.0, "description": "Welcome to FixConnect Vijayawada (Flat Rs 100 off)"},
        "COOLSUMMER10": {"discount_pct": 10.0, "max_discount_inr": 250.0, "min_order_inr": 799.0, "description": "10% off AC Jet Cleaning"},
        "REPEATCARE": {"discount_inr": 150.0, "min_order_inr": 599.0, "description": "Loyal Customer Revisit Appreciation"}
    }

    def __init__(self):
        # Customer wallet balances: customer_id -> {"coins": int, "tier": str, "history": list}
        self.customer_wallets: Dict[int, Dict[str, Any]] = {}

    def get_or_create_wallet(self, customer_id: int) -> Dict[str, Any]:
        """Retrieves or creates a FixConnect rewards wallet."""
        if customer_id not in self.customer_wallets:
            self.customer_wallets[customer_id] = {
                "customer_id": customer_id,
                "coin_balance": 100,  # 100 Signup bonus coins
                "tier": "BRONZE",
                "total_earned_coins": 100,
                "transactions": [
                    {"type": "SIGNUP_BONUS", "coins": 100, "timestamp": datetime.now().isoformat()}
                ]
            }
        return self.customer_wallets[customer_id]

    def award_service_completion_coins(self, customer_id: int, invoice_amount: float) -> Dict[str, Any]:
        """Awards 5% of taxable labor charges back as FixConnect Coins."""
        wallet = self.get_or_create_wallet(customer_id)
        coins_earned = max(10, int(invoice_amount * 0.05))

        wallet["coin_balance"] += coins_earned
        wallet["total_earned_coins"] += coins_earned
        wallet["transactions"].append({
            "type": "BOOKING_CASHBACK",
            "coins": coins_earned,
            "invoice_amount": invoice_amount,
            "timestamp": datetime.now().isoformat()
        })

        # Upgrade tier
        if wallet["total_earned_coins"] >= 1000:
            wallet["tier"] = "PLATINUM"
        elif wallet["total_earned_coins"] >= 500:
            wallet["tier"] = "GOLD"
        elif wallet["total_earned_coins"] >= 250:
            wallet["tier"] = "SILVER"

        return {
            "customer_id": customer_id,
            "coins_awarded": coins_earned,
            "new_balance": wallet["coin_balance"],
            "current_tier": wallet["tier"]
        }

    def apply_coupon_and_coins(
        self,
        customer_id: int,
        invoice_total: float,
        coupon_code: Optional[str] = None,
        coins_to_redeem: int = 0
    ) -> Dict[str, Any]:
        """
        Validates promotional coupon and redeems FixConnect Coins against invoice.
        Enforces maximum 20% coin redemption cap.
        """
        wallet = self.get_or_create_wallet(customer_id)
        coupon_discount = 0.0
        coupon_details = None

        if coupon_code:
            code_clean = coupon_code.strip().upper()
            c_info = self.ACTIVE_COUPONS.get(code_clean)
            if c_info:
                if invoice_total >= c_info.get("min_order_inr", 0):
                    if "discount_inr" in c_info:
                        coupon_discount = c_info["discount_inr"]
                    elif "discount_pct" in c_info:
                        disc = (invoice_total * c_info["discount_pct"]) / 100.0
                        coupon_discount = min(disc, c_info.get("max_discount_inr", 9999.0))
                    coupon_details = c_info

        # Redeem coins
        max_allowed_coins = int((invoice_total * self.MAX_REDEMPTION_PCT_PER_INVOICE) / self.COIN_VALUE_INR)
        actual_coins_redeemed = min(coins_to_redeem, wallet["coin_balance"], max_allowed_coins)
        coin_discount = round(actual_coins_redeemed * self.COIN_VALUE_INR, 2)

        if actual_coins_redeemed > 0:
            wallet["coin_balance"] -= actual_coins_redeemed
            wallet["transactions"].append({
                "type": "COIN_REDEMPTION",
                "coins": -actual_coins_redeemed,
                "timestamp": datetime.now().isoformat()
            })

        total_discount = round(coupon_discount + coin_discount, 2)
        net_payable = max(0.0, round(invoice_total - total_discount, 2))

        return {
            "customer_id": customer_id,
            "original_invoice": invoice_total,
            "coupon_code": coupon_code,
            "coupon_discount": coupon_discount,
            "coins_redeemed": actual_coins_redeemed,
            "coin_discount_inr": coin_discount,
            "total_discount": total_discount,
            "net_payable_amount": net_payable,
            "remaining_coin_balance": wallet["coin_balance"]
        }


# Global singleton instance
customer_loyalty_service = CustomerLoyaltyRewardsService()
