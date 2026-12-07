"""
FIXCONNECT - Customer Subscription Benefit, Proration & Dunning Engine
Honors platform policy: INR 0 Booking Fee and INR 199 Doorstep Inspection Cap.
"""

from datetime import date, timedelta

PLATFORM_BOOKING_FEE_INR = 0.0
DOORSTEP_INSPECTION_CAP_INR = 199.0
MAX_DUNNING_ATTEMPTS = 3
DUNNING_CADENCE_CHANNELS = ('WHATSAPP', 'SMS', 'EMAIL')
DUNNING_GRACE_DAYS = (3, 7, 12)


def compute_cycle_dates(start_iso: str, billing_cycle: str) -> tuple[str, str]:
    start_dt = date.fromisoformat(start_iso) if start_iso else date.today()
    days = 365 if billing_cycle == 'ANNUAL' else 30
    renewal_dt = start_dt + timedelta(days=days)
    return start_dt.isoformat(), renewal_dt.isoformat()


def calculate_benefit_discount(
    *,
    benefit_type: str,
    base_amount_inr: float,
    inspections_used: int,
    free_inspections_quota: int,
    coverage_claimed_inr: float,
    annual_coverage_cap_inr: float,
    labor_discount_pct: float,
) -> dict:
    """Compute eligible discount honoring remaining quota and annual coverage cap."""
    remaining_cap = max(0.0, round(float(annual_coverage_cap_inr) - float(coverage_claimed_inr), 2))
    remaining_inspections = max(0, int(free_inspections_quota) - int(inspections_used))

    if remaining_cap <= 0.0:
        return {
            'eligible': False,
            'discount_inr': 0.0,
            'net_payable_inr': round(base_amount_inr, 2),
            'reason': 'Annual coverage cap exhausted',
        }

    if benefit_type == 'INSPECTION_FEE_WAIVER':
        if remaining_inspections <= 0:
            return {
                'eligible': False,
                'discount_inr': 0.0,
                'net_payable_inr': round(min(base_amount_inr or DOORSTEP_INSPECTION_CAP_INR, DOORSTEP_INSPECTION_CAP_INR), 2),
                'reason': 'Free doorstep inspection quota exhausted',
            }
        capped_fee = min(base_amount_inr if base_amount_inr > 0 else DOORSTEP_INSPECTION_CAP_INR, DOORSTEP_INSPECTION_CAP_INR)
        discount = min(capped_fee, remaining_cap)
        return {
            'eligible': True,
            'discount_inr': round(discount, 2),
            'net_payable_inr': round(max(0.0, capped_fee - discount), 2),
            'reason': 'Doorstep inspection fee waived under membership benefit',
        }

    if benefit_type == 'LABOR_DISCOUNT':
        raw_discount = round(float(base_amount_inr) * (float(labor_discount_pct) / 100.0), 2)
        discount = min(raw_discount, remaining_cap)
        return {
            'eligible': discount > 0,
            'discount_inr': round(discount, 2),
            'net_payable_inr': round(max(0.0, base_amount_inr - discount), 2),
            'reason': f'{labor_discount_pct:.1f}% member labor discount applied' if discount > 0 else 'No discount applicable',
        }

    # PRIORITY_DISPATCH has zero monetary booking surcharge (INR 0 booking fee invariant)
    return {
        'eligible': True,
        'discount_inr': PLATFORM_BOOKING_FEE_INR,
        'net_payable_inr': round(base_amount_inr, 2),
        'reason': 'Priority technician SLA dispatch unlocked (INR 0 booking fee)',
    }


def plan_upgrade_proration(
    *,
    current_price_inr: float,
    new_price_inr: float,
    days_remaining: int,
    total_cycle_days: int,
) -> dict:
    """Calculate pro-rata upgrade charge/credit when switching tiers mid-cycle."""
    safe_total = max(1, int(total_cycle_days))
    safe_rem = max(0, min(int(days_remaining), safe_total))
    unused_credit = round((float(current_price_inr) * safe_rem) / safe_total, 2)
    new_prorated = round((float(new_price_inr) * safe_rem) / safe_total, 2)
    delta = round(new_prorated - unused_credit, 2)
    return {
        'unused_credit_inr': unused_credit,
        'new_prorated_cost_inr': new_prorated,
        'net_upgrade_payable_inr': max(0.0, delta),
        'wallet_credit_inr': abs(delta) if delta < 0 else 0.0,
    }


def next_dunning_step(current_stage: int, base_date_iso: str | None = None) -> dict:
    """Return channel, attempt number, and grace expiration date for next dunning touch."""
    next_stage = int(current_stage) + 1
    if next_stage > MAX_DUNNING_ATTEMPTS:
        return {
            'exhausted': True,
            'attempt_number': next_stage,
            'channel': 'EMAIL',
            'grace_until': (date.fromisoformat(base_date_iso) if base_date_iso else date.today()).isoformat(),
        }
    idx = next_stage - 1
    anchor = date.fromisoformat(base_date_iso) if base_date_iso else date.today()
    grace_until = anchor + timedelta(days=DUNNING_GRACE_DAYS[idx])
    return {
        'exhausted': False,
        'attempt_number': next_stage,
        'channel': DUNNING_CADENCE_CHANNELS[idx],
        'grace_until': grace_until.isoformat(),
    }
