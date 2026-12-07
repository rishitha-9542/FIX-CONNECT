"""
FIXCONNECT - Device Reconditioning Grading & Margin Helpers
"""


class ReconditioningError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def evaluate_qc_grade(electrical_safety_ok: bool, cosmetic_score: int) -> tuple[str, int]:
    if not electrical_safety_ok:
        return 'SCRAP', 0
    if int(cosmetic_score) >= 85:
        return 'GRADE_A', 12
    if int(cosmetic_score) >= 65:
        return 'GRADE_B', 6
    return 'SCRAP', 0


def compute_resale_economics(total_cost_inr: float, target_price_inr: float) -> dict:
    cost = round(float(total_cost_inr), 2)
    price = round(float(target_price_inr), 2)
    margin_pct = round(((price - cost) / max(price, 1.0)) * 100.0, 2)
    return {'total_cost_inr': cost, 'suggested_price_inr': price, 'margin_pct': margin_pct}
