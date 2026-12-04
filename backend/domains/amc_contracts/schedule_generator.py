"""
FIXCONNECT - AMC Preventive Visit Schedule Generator & SLA Evaluator
Generates conflict-free periodic maintenance visit dates within contract bounds,
supports window-bounded rescheduling, marks overdue visits as MISSED, and
calculates SLA breach credit eligibility.
"""

from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from backend.domains.amc_contracts.validators import (
    AMCValidationError,
    FREQUENCY_DAYS,
    today_utc,
    validate_visit_reschedule,
)

WINDOW_SLACK_DAYS = {
    'MONTHLY': 5,
    'QUARTERLY': 10,
    'BIANNUAL': 15,
}

TWO_PLACES = Decimal('0.01')
ZERO = Decimal('0.00')
MIN_SLA_CREDIT = Decimal('100.00')


def generate_visit_schedule(
    start_date: date,
    end_date: date,
    visit_frequency: str,
    included_visits: int,
    starting_sequence: int = 1,
    existing_dates: set = None,
) -> list[dict]:
    """
    Generates `included_visits` conflict-free periodic visit slots within [start_date, end_date].
    Uses exact cadence (MONTHLY=30d, QUARTERLY=90d, BIANNUAL=180d) whenever the term
    accommodates all intervals, and gracefully packs remaining visits if extra bonus
    visits are configured on a plan.
    """
    if included_visits < 1:
        raise AMCValidationError("included_visits must be >= 1.")
    if end_date <= start_date:
        raise AMCValidationError("end_date must be after start_date.")
    if visit_frequency not in FREQUENCY_DAYS:
        raise AMCValidationError(f"Unsupported visit_frequency '{visit_frequency}'.")

    interval_days = FREQUENCY_DAYS[visit_frequency]
    slack_days = WINDOW_SLACK_DAYS[visit_frequency]
    total_days = (end_date - start_date).days
    used_dates = set(existing_dates or set())

    span_needed = interval_days * max(0, included_visits - 1)
    if span_needed <= total_days:
        step_days = interval_days
        spare_days = total_days - span_needed
        initial_offset = min(15, spare_days // 2)
    else:
        # Bonus visits beyond standard cadence: distribute evenly within term
        step_days = max(1, total_days // included_visits)
        initial_offset = min(7, step_days // 2)

    schedule = []
    for idx in range(included_visits):
        nominal_offset = initial_offset + idx * step_days
        target_date = min(end_date, start_date + timedelta(days=nominal_offset))
        window_start = max(start_date, target_date - timedelta(days=slack_days))
        window_end = min(end_date, target_date + timedelta(days=slack_days))

        chosen_date = _pick_conflict_free_date(target_date, window_start, window_end, used_dates)
        used_dates.add(chosen_date)

        schedule.append({
            'visit_sequence': starting_sequence + idx,
            'scheduled_date': chosen_date,
            'window_start_date': window_start,
            'window_end_date': window_end,
            'status': 'UPCOMING',
        })

    return schedule


def _pick_conflict_free_date(
    target_date: date,
    window_start: date,
    window_end: date,
    used_dates: set,
) -> date:
    """Finds the nearest conflict-free date inside [window_start, window_end]."""
    if target_date not in used_dates:
        return target_date

    max_delta = max((window_end - target_date).days, (target_date - window_start).days)
    for offset in range(1, max_delta + 1):
        for candidate in (target_date + timedelta(days=offset), target_date - timedelta(days=offset)):
            if window_start <= candidate <= window_end and candidate not in used_dates:
                return candidate
    return target_date


def reschedule_visit(
    visit,
    new_date: date,
    subscription,
    sibling_visits: list = None,
    as_of_date: date = None,
):
    """Validates and updates a visit's scheduled_date within its allowable window."""
    validate_visit_reschedule(visit, new_date, subscription, as_of_date=as_of_date)

    if sibling_visits:
        for other in sibling_visits:
            if other.id != visit.id and other.status in ('UPCOMING', 'BOOKED') and other.scheduled_date == new_date:
                raise AMCValidationError(
                    f"Date {new_date.isoformat()} conflicts with Visit #{other.visit_sequence} on this contract."
                )

    visit.scheduled_date = new_date
    return visit


def mark_overdue_missed_visits(visits: list, as_of_date: date = None) -> list:
    """Marks any UPCOMING or BOOKED visits whose window_end_date < as_of_date as MISSED."""
    ref_date = as_of_date or today_utc()
    marked = []
    for visit in visits:
        if visit.status in ('UPCOMING', 'BOOKED') and visit.window_end_date < ref_date:
            visit.status = 'MISSED'
            marked.append(visit)
    return marked


def evaluate_sla_breach_credit(subscription, visit, dispatch_delay_hours: int) -> dict:
    """
    Determines whether a technician dispatch delay breached the plan's priority_sla_hours.
    If breached, awards 10% of single-visit value (minimum INR 100.00, capped at visit value).
    """
    plan = subscription.plan
    sla_hours = int(plan.priority_sla_hours) if plan else 24
    delay_hours = max(0, int(dispatch_delay_hours or 0))

    if subscription.status != 'ACTIVE' or visit.status == 'CANCELLED' or delay_hours <= sla_hours:
        return {
            'eligible': False,
            'sla_hours': sla_hours,
            'actual_hours': delay_hours,
            'breach_hours': max(0, delay_hours - sla_hours),
            'credit_amount': ZERO,
        }

    visits_total = max(1, int(subscription.visits_total or 1))
    taxable_paid = max(ZERO, Decimal(str(subscription.total_paid)) - Decimal(str(subscription.gst_paid)))
    per_visit_value = (taxable_paid / Decimal(visits_total)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)

    ten_percent = (per_visit_value * Decimal('0.10')).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    credit_amount = min(per_visit_value, max(MIN_SLA_CREDIT, ten_percent))

    return {
        'eligible': True,
        'sla_hours': sla_hours,
        'actual_hours': delay_hours,
        'breach_hours': delay_hours - sla_hours,
        'credit_amount': credit_amount,
    }
