"""
FIXCONNECT - Service Catalog v2 Bundle Pricing & Cap Validators
"""

MAX_INSPECTION_FEE_INR = 199.0


class CatalogError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def compute_bundle_pricing(items_with_rates: list[tuple[float, int]], discount_pct: float) -> dict:
    list_total = round(sum(float(rate) * int(qty) for rate, qty in items_with_rates), 2)
    savings = round(list_total * (float(discount_pct) / 100.0), 2)
    net_payable = round(max(0.0, list_total - savings), 2)
    return {
        'booking_fee_inr': 0.0,
        'list_total_inr': list_total,
        'savings_inr': savings,
        'net_payable_inr': net_payable,
    }
