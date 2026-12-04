"""
FIXCONNECT - AMC Renewal Engine, Expiration Sweeper & Revenue Recognition Schedule
"""

import calendar
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from backend.extensions import db
from backend.domains.amc_contracts.models import (
    AMCPlan,
    AMCSubscription,
    AMCVisitSchedule,
    AMCRenewalEvent,
)
from backend.domains.amc_contracts.pricing_proration import (
    calculate_quote,
    serialize_pricing_dict,
)
from backend.domains.amc_contracts.schedule_generator import (
    generate_visit_schedule,
    mark_overdue_missed_visits,
)
from backend.domains.amc_contracts.validators import (
    AMCStateError,
    AMCValidationError,
    TIER_RANK,
    today_utc,
)

TWO_PLACES = Decimal('0.01')
ZERO = Decimal('0.00')
LOYALTY_RENEWAL_DISCOUNT_PCT = Decimal('5.00')


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def add_months(source_date: date, months: int) -> date:
    """Adds calendar months to source_date while clamping to target month length."""
    if months < 0:
        raise AMCValidationError("months must be non-negative.")
    month_index = source_date.month - 1 + months
    year = source_date.year + month_index // 12
    month = month_index % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(source_date.day, last_day))


def is_zero_lapse_renewal(subscription: AMCSubscription, as_of_date: date = None) -> bool:
    """
    Returns True when a subscription renews without a coverage gap
    (status is ACTIVE and renewal occurs on or before end_date).
    """
    ref_date = as_of_date or today_utc()
    return subscription.status == 'ACTIVE' and ref_date <= subscription.end_date


def process_renewal(
    subscription: AMCSubscription,
    target_plan: AMCPlan = None,
    actor_user_id: int = None,
    as_of_date: date = None,
    promo_discount_pct: Decimal = ZERO,
) -> dict:
    """
    Renews (or upgrades at renewal) an AMC subscription:
      - Applies 5% loyalty discount when zero coverage lapse.
      - Extends end_date from existing end_date (if active/non-lapsed) or as_of_date (if expired).
      - Appends new periodic preventive visits for the new term.
      - Records an AMCRenewalEvent ledger entry.
    """
    ref_date = as_of_date or today_utc()
    if subscription.status == 'CANCELLED':
        raise AMCStateError("Cancelled subscriptions cannot be renewed. Please purchase a new plan.")

    plan = target_plan or subscription.plan
    if not plan or not plan.is_active:
        raise AMCValidationError("Target AMC plan is inactive or unavailable for renewal.")

    zero_lapse = is_zero_lapse_renewal(subscription, as_of_date=ref_date)
    loyalty_pct = LOYALTY_RENEWAL_DISCOUNT_PCT if zero_lapse else ZERO

    quote = calculate_quote(
        base_price=plan.base_price,
        gst_rate_pct=plan.gst_rate_pct,
        unit_count=1,
        promo_discount_pct=promo_discount_pct,
        loyalty_discount_pct=loyalty_pct,
    )

    previous_end_date = subscription.end_date
    if zero_lapse:
        term_start = subscription.end_date
    else:
        term_start = ref_date
        subscription.status = 'ACTIVE'

    new_end_date = add_months(term_start, plan.duration_months)

    existing_visits = subscription.visits.all()
    max_seq = max((v.visit_sequence for v in existing_visits), default=0)
    existing_dates = {v.scheduled_date for v in existing_visits}

    new_visit_specs = generate_visit_schedule(
        start_date=term_start,
        end_date=new_end_date,
        visit_frequency=plan.visit_frequency,
        included_visits=plan.included_visits,
        starting_sequence=max_seq + 1,
        existing_dates=existing_dates,
    )

    for spec in new_visit_specs:
        db.session.add(AMCVisitSchedule(subscription_id=subscription.id, **spec))

    is_upgrade = (
        subscription.plan_id != plan.id
        and TIER_RANK.get(plan.tier, 0) > TIER_RANK.get(subscription.plan.tier, 0)
    )
    event_type = 'UPGRADED' if is_upgrade else 'RENEWED'

    subscription.plan_id = plan.id
    subscription.end_date = new_end_date
    subscription.visits_total = int(subscription.visits_total or 0) + plan.included_visits
    subscription.visits_remaining = int(subscription.visits_remaining or 0) + plan.included_visits
    subscription.total_paid = _q(Decimal(str(subscription.total_paid)) + quote['total_payable'])
    subscription.gst_paid = _q(Decimal(str(subscription.gst_paid)) + quote['gst_amount'])

    event = AMCRenewalEvent(
        subscription_id=subscription.id,
        event_type=event_type,
        previous_end_date=previous_end_date,
        new_end_date=new_end_date,
        amount_delta=quote['total_payable'],
        notes=(
            f"{event_type} under {plan.plan_code} "
            f"({'5% zero-lapse loyalty discount applied' if zero_lapse else 'standard renewal'})."
        ),
        actor_user_id=actor_user_id,
    )
    db.session.add(event)
    db.session.flush()

    return {
        'subscription': subscription,
        'event': event,
        'zero_lapse_loyalty_applied': zero_lapse,
        'quote': serialize_pricing_dict(quote),
        'added_visits_count': len(new_visit_specs),
    }


def sweep_expired_contracts(as_of_date: date = None, actor_user_id: int = None) -> dict:
    """
    Batch job to:
      1) Expire ACTIVE/PAUSED subscriptions whose end_date < as_of_date.
      2) Mark overdue UPCOMING/BOOKED visits across active contracts as MISSED.
    """
    ref_date = as_of_date or today_utc()

    overdue_subs = AMCSubscription.query.filter(
        AMCSubscription.status.in_(['ACTIVE', 'PAUSED']),
        AMCSubscription.end_date < ref_date,
    ).all()

    expired_contracts = []
    for sub in overdue_subs:
        sub.status = 'EXPIRED'
        for visit in sub.visits.all():
            if visit.status in ('UPCOMING', 'BOOKED'):
                visit.status = 'MISSED' if visit.window_end_date < ref_date else 'SKIPPED'

        fallback_actor = actor_user_id
        if fallback_actor is None and sub.customer:
            fallback_actor = sub.customer.user_id

        db.session.add(AMCRenewalEvent(
            subscription_id=sub.id,
            event_type='EXPIRED',
            previous_end_date=sub.end_date,
            new_end_date=sub.end_date,
            amount_delta=ZERO,
            notes=f"Contract automatically expired on {ref_date.isoformat()} sweep.",
            actor_user_id=fallback_actor,
        ))
        expired_contracts.append(sub.contract_number)

    active_visits = AMCVisitSchedule.query.join(AMCSubscription).filter(
        AMCSubscription.status == 'ACTIVE',
        AMCVisitSchedule.status.in_(['UPCOMING', 'BOOKED']),
        AMCVisitSchedule.window_end_date < ref_date,
    ).all()
    missed_visits = mark_overdue_missed_visits(active_visits, as_of_date=ref_date)

    db.session.flush()
    return {
        'as_of_date': ref_date.isoformat(),
        'expired_count': len(expired_contracts),
        'expired_contracts': expired_contracts,
        'missed_visits_marked': len(missed_visits),
    }


def generate_revenue_schedule_and_forecast(as_of_date: date = None) -> dict:
    """
    Computes Ind AS 115 / ASC 606 straight-line deferred vs earned AMC revenue
    recognition and builds a 12-month renewal forecast & recognition schedule.
    """
    ref_date = as_of_date or today_utc()
    subscriptions = AMCSubscription.query.filter(
        AMCSubscription.status != 'PENDING_ACTIVATION'
    ).order_by(AMCSubscription.start_date.asc()).all()

    total_net_billed = ZERO
    total_gst_collected = ZERO
    total_refunded = ZERO
    total_earned = ZERO
    total_unearned = ZERO
    active_count = 0
    expiring_30d_count = 0
    projected_renewal_30d = ZERO

    contract_rows = []
    # Pre-seed 12 monthly buckets starting from ref_date's month
    monthly_buckets = {}
    base_month = date(ref_date.year, ref_date.month, 1)
    for m_idx in range(12):
        m_start = add_months(base_month, m_idx)
        key = m_start.strftime('%Y-%m')
        monthly_buckets[key] = {
            'month': key,
            'recognized_revenue': ZERO,
            'renewals_due_count': 0,
            'projected_renewal_value': ZERO,
        }

    for sub in subscriptions:
        gross_paid = Decimal(str(sub.total_paid or 0))
        gst_paid = Decimal(str(sub.gst_paid or 0))
        refund_amt = Decimal(str(sub.refund_amount or 0))
        net_taxable = max(ZERO, _q(gross_paid - gst_paid - refund_amt))

        total_net_billed = _q(total_net_billed + net_taxable)
        total_gst_collected = _q(total_gst_collected + gst_paid)
        total_refunded = _q(total_refunded + refund_amt)

        total_days = max(1, (sub.end_date - sub.start_date).days)
        if sub.status in ('EXPIRED', 'CANCELLED'):
            earned = net_taxable
            unearned = ZERO
        else:
            active_count += 1
            if ref_date <= sub.start_date:
                elapsed_days = 0
            elif ref_date >= sub.end_date:
                elapsed_days = total_days
            else:
                elapsed_days = (ref_date - sub.start_date).days
            earned = _q(net_taxable * Decimal(elapsed_days) / Decimal(total_days))
            unearned = max(ZERO, _q(net_taxable - earned))

            if sub.status == 'ACTIVE' and ref_date <= sub.end_date <= ref_date + timedelta(days=30):
                expiring_30d_count += 1
                plan_price = Decimal(str(sub.plan.base_price)) if sub.plan else net_taxable
                discounted = _q(plan_price * (Decimal('100.00') - LOYALTY_RENEWAL_DISCOUNT_PCT) / Decimal('100.00'))
                projected_renewal_30d = _q(projected_renewal_30d + discounted)

            # Distribute remaining unearned across future monthly buckets
            if sub.status == 'ACTIVE' and sub.end_date >= base_month:
                end_key = sub.end_date.strftime('%Y-%m')
                if end_key in monthly_buckets and sub.auto_renew:
                    monthly_buckets[end_key]['renewals_due_count'] += 1
                    plan_price = Decimal(str(sub.plan.base_price)) if sub.plan else net_taxable
                    discounted = _q(plan_price * (Decimal('100.00') - LOYALTY_RENEWAL_DISCOUNT_PCT) / Decimal('100.00'))
                    monthly_buckets[end_key]['projected_renewal_value'] = _q(
                        monthly_buckets[end_key]['projected_renewal_value'] + discounted
                    )

                daily_rate = net_taxable / Decimal(total_days)
                for key, bucket in monthly_buckets.items():
                    yr, mo = map(int, key.split('-'))
                    m_start = date(yr, mo, 1)
                    m_end = date(yr, mo, calendar.monthrange(yr, mo)[1])
                    overlap_start = max(sub.start_date, m_start)
                    overlap_end = min(sub.end_date, m_end)
                    if overlap_end >= overlap_start:
                        overlap_days = (overlap_end - overlap_start).days + 1
                        bucket_rev = _q(daily_rate * Decimal(overlap_days))
                        bucket['recognized_revenue'] = _q(bucket['recognized_revenue'] + bucket_rev)

        total_earned = _q(total_earned + earned)
        total_unearned = _q(total_unearned + unearned)

        contract_rows.append({
            'subscription_id': sub.id,
            'contract_number': sub.contract_number,
            'status': sub.status,
            'plan_code': sub.plan.plan_code if sub.plan else None,
            'start_date': sub.start_date.isoformat(),
            'end_date': sub.end_date.isoformat(),
            'net_taxable_value': float(net_taxable),
            'earned_revenue': float(earned),
            'unearned_deferred_revenue': float(unearned),
            'auto_renew': bool(sub.auto_renew),
        })

    serialized_buckets = [
        {
            'month': b['month'],
            'recognized_revenue': float(b['recognized_revenue']),
            'renewals_due_count': b['renewals_due_count'],
            'projected_renewal_value': float(b['projected_renewal_value']),
        }
        for b in monthly_buckets.values()
    ]

    return {
        'as_of_date': ref_date.isoformat(),
        'summary': {
            'total_contracts': len(subscriptions),
            'active_contracts': active_count,
            'total_net_billed': float(total_net_billed),
            'total_gst_collected': float(total_gst_collected),
            'total_refunded': float(total_refunded),
            'total_earned_revenue': float(total_earned),
            'total_unearned_deferred_revenue': float(total_unearned),
            'expiring_within_30_days': expiring_30d_count,
            'projected_30d_renewal_revenue': float(projected_renewal_30d),
        },
        'contracts': contract_rows,
        'monthly_schedule': serialized_buckets,
    }
