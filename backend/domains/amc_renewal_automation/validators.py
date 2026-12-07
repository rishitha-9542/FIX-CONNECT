"""
FIXCONNECT - AMC Renewal Quote & Discount Calculator
"""

MAX_RENEWAL_DISCOUNT_PCT = 30.0


class AmcRenewalError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def calculate_renewal_quote(
    *,
    base_renewal_inr: float,
    appliance_count: int,
    days_to_expiry: int,
    min_appliances: int = 2,
    early_bird_days: int = 15,
    loyalty_discount_pct: float = 10.0,
    multi_unit_bonus_pct: float = 5.0,
) -> dict:
    total_pct = float(loyalty_discount_pct) if days_to_expiry >= early_bird_days else 0.0
    if appliance_count >= min_appliances:
        total_pct += float(multi_unit_bonus_pct)
    bounded_pct = round(min(MAX_RENEWAL_DISCOUNT_PCT, max(0.0, total_pct)), 2)
    net_total = round(float(base_renewal_inr) * (1.0 - (bounded_pct / 100.0)), 2)
    return {'discount_pct': bounded_pct, 'quoted_total_inr': net_total}
