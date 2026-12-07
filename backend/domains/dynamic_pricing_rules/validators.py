"""
FIXCONNECT - Dynamic Pricing Rules Input Validation
"""

VALID_SEASONS = {'STANDARD', 'SUMMER_PEAK', 'MONSOON', 'FESTIVE'}
VALID_TIME_BANDS = {'OFF_PEAK', 'STANDARD', 'EVENING_PEAK', 'EMERGENCY'}
VALID_SEGMENTS = {'SENIOR_CITIZEN', 'LOYALTY', 'FIRST_TIME', 'OFF_PEAK'}
HARD_INSPECTION_FEE_CAP = 199.0


class PricingRuleError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_rule_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise PricingRuleError("JSON payload required", 400)
    zone = str(payload.get('zone_code', 'DEFAULT')).upper().strip()
    device = str(payload.get('device_category', 'ALL')).upper().strip()
    season = str(payload.get('season_tag', 'STANDARD')).upper().strip()
    band = str(payload.get('time_band', 'STANDARD')).upper().strip()
    if not zone or not device:
        raise PricingRuleError("zone_code and device_category are required", 400)
    if season not in VALID_SEASONS:
        raise PricingRuleError(f"Invalid season_tag '{season}'", 400)
    if band not in VALID_TIME_BANDS:
        raise PricingRuleError(f"Invalid time_band '{band}'", 400)
    try:
        multiplier = float(payload.get('multiplier', 1.0))
        flat_rebate = float(payload.get('flat_rebate_inr', 0.0))
        max_insp = float(payload.get('max_inspection_fee_inr', HARD_INSPECTION_FEE_CAP))
        priority = int(payload.get('priority_order', 100))
    except (TypeError, ValueError) as exc:
        raise PricingRuleError("Numeric rule parameters must be valid numbers", 400) from exc

    if not (0.5 <= multiplier <= 2.5):
        raise PricingRuleError("multiplier must be within [0.5, 2.5]", 422)
    if flat_rebate < 0:
        raise PricingRuleError("flat_rebate_inr cannot be negative", 400)
    if max_insp > HARD_INSPECTION_FEE_CAP or max_insp < 0:
        raise PricingRuleError("max_inspection_fee_inr cannot exceed INR 199 platform cap", 422)

    return {
        'rule_code': str(payload.get('rule_code', '')).upper().strip(),
        'zone_code': zone,
        'device_category': device,
        'season_tag': season,
        'time_band': band,
        'multiplier': round(multiplier, 3),
        'flat_rebate_inr': round(flat_rebate, 2),
        'max_inspection_fee_inr': round(max_insp, 2),
        'priority_order': priority,
        'is_active': bool(payload.get('is_active', True)),
    }


def validate_voucher_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise PricingRuleError("JSON payload required", 400)
    code = str(payload.get('voucher_code', '')).upper().strip()
    segment = str(payload.get('beneficiary_segment', 'LOYALTY')).upper().strip()
    if len(code) < 3:
        raise PricingRuleError("voucher_code must be at least 3 characters", 400)
    if segment not in VALID_SEGMENTS:
        raise PricingRuleError(f"Unsupported beneficiary_segment '{segment}'", 400)
    try:
        pct = float(payload.get('discount_pct', 10.0))
        max_disc = float(payload.get('max_discount_inr', 300.0))
        min_labor = float(payload.get('min_labor_inr', 400.0))
    except (TypeError, ValueError) as exc:
        raise PricingRuleError("Voucher discount parameters must be numeric", 400) from exc
    if not (1.0 <= pct <= 60.0) or max_disc <= 0 or min_labor < 0:
        raise PricingRuleError("Voucher parameters outside permitted pricing guardrails", 422)
    return {
        'voucher_code': code,
        'beneficiary_segment': segment,
        'discount_pct': round(pct, 2),
        'max_discount_inr': round(max_disc, 2),
        'min_labor_inr': round(min_labor, 2),
        'is_active': bool(payload.get('is_active', True)),
    }
