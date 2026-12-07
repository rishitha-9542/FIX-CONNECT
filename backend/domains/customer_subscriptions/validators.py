"""
FIXCONNECT - Customer Subscriptions Input Validation
"""

VALID_TIERS = {'SILVER', 'GOLD', 'PLATINUM'}
VALID_BILLING_CYCLES = {'MONTHLY', 'ANNUAL'}
VALID_SUB_STATUSES = {'ACTIVE', 'PAST_DUE', 'PAUSED', 'CANCELLED', 'EXPIRED'}
VALID_BENEFIT_TYPES = {'INSPECTION_FEE_WAIVER', 'LABOR_DISCOUNT', 'PRIORITY_DISPATCH'}
VALID_DUNNING_CHANNELS = {'EMAIL', 'SMS', 'WHATSAPP'}


class SubscriptionDomainError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_plan_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise SubscriptionDomainError("JSON body is required", 400)
    plan_name = str(payload.get('plan_name', '')).strip()
    if len(plan_name) < 3:
        raise SubscriptionDomainError("plan_name must be at least 3 characters", 400)
    tier = str(payload.get('tier', 'GOLD')).upper().strip()
    if tier not in VALID_TIERS:
        raise SubscriptionDomainError(f"Unsupported tier '{tier}'", 400)
    cycle = str(payload.get('billing_cycle', 'ANNUAL')).upper().strip()
    if cycle not in VALID_BILLING_CYCLES:
        raise SubscriptionDomainError(f"Unsupported billing_cycle '{cycle}'", 400)
    try:
        price_inr = float(payload.get('price_inr', 0))
        quota = int(payload.get('free_inspections_quota', 4))
        cap_inr = float(payload.get('annual_coverage_cap_inr', 5000.0))
        discount_pct = float(payload.get('labor_discount_pct', 15.0))
        sla_hours = int(payload.get('priority_sla_hours', 4))
    except (TypeError, ValueError) as exc:
        raise SubscriptionDomainError("Numeric plan fields must be valid numbers", 400) from exc

    if price_inr <= 0:
        raise SubscriptionDomainError("price_inr must be greater than zero", 400)
    if quota < 0 or quota > 50:
        raise SubscriptionDomainError("free_inspections_quota must be between 0 and 50", 400)
    if cap_inr < 0:
        raise SubscriptionDomainError("annual_coverage_cap_inr cannot be negative", 400)
    if not (0.0 <= discount_pct <= 50.0):
        raise SubscriptionDomainError("labor_discount_pct must be between 0 and 50", 400)
    if not (1 <= sla_hours <= 48):
        raise SubscriptionDomainError("priority_sla_hours must be between 1 and 48", 400)

    return {
        'plan_code': str(payload.get('plan_code', '')).strip().upper(),
        'plan_name': plan_name,
        'tier': tier,
        'billing_cycle': cycle,
        'price_inr': round(price_inr, 2),
        'free_inspections_quota': quota,
        'annual_coverage_cap_inr': round(cap_inr, 2),
        'labor_discount_pct': round(discount_pct, 2),
        'priority_sla_hours': sla_hours,
        'is_active': bool(payload.get('is_active', True)),
    }


def validate_benefit_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise SubscriptionDomainError("JSON body is required", 400)
    try:
        booking_id = int(payload.get('booking_id', 0))
    except (TypeError, ValueError) as exc:
        raise SubscriptionDomainError("booking_id must be an integer", 400) from exc
    if booking_id <= 0:
        raise SubscriptionDomainError("booking_id must be positive", 400)
    benefit_type = str(payload.get('benefit_type', 'INSPECTION_FEE_WAIVER')).upper().strip()
    if benefit_type not in VALID_BENEFIT_TYPES:
        raise SubscriptionDomainError(f"Unsupported benefit_type '{benefit_type}'", 400)
    try:
        base_amount = float(payload.get('base_amount_inr', 199.0))
    except (TypeError, ValueError) as exc:
        raise SubscriptionDomainError("base_amount_inr must be numeric", 400) from exc
    if base_amount < 0:
        raise SubscriptionDomainError("base_amount_inr cannot be negative", 400)
    return {
        'booking_id': booking_id,
        'benefit_type': benefit_type,
        'base_amount_inr': round(base_amount, 2),
        'notes': str(payload.get('notes', '')).strip()[:240] or None,
    }
