"""
FIXCONNECT - AMC Pricing, GST, Upgrade Differential & Pro-Rata Refund Engine
All monetary math uses Decimal with ROUND_HALF_UP to 2 decimal places.
"""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from backend.domains.amc_contracts.validators import AMCValidationError, today_utc

TWO_PLACES = Decimal('0.01')
ZERO = Decimal('0.00')
HUNDRED = Decimal('100.00')
DEFAULT_CANCELLATION_FEE_PCT = Decimal('5.00')


def _d(value) -> Decimal:
    return Decimal(str(value))


def _q(value: Decimal) -> Decimal:
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def get_multi_unit_discount_pct(unit_count: int) -> Decimal:
    """Returns volume discount percentage based on covered appliance count."""
    if unit_count >= 10:
        return Decimal('15.00')
    if unit_count >= 5:
        return Decimal('10.00')
    if unit_count >= 2:
        return Decimal('5.00')
    return ZERO


def calculate_quote(
    base_price,
    gst_rate_pct=Decimal('18.00'),
    unit_count: int = 1,
    promo_discount_pct=ZERO,
    loyalty_discount_pct=ZERO,
) -> dict:
    """
    Computes exact multi-unit quote with CGST/SGST split using ROUND_HALF_UP.
    All numeric outputs are exact Decimal instances quantized to 0.01.
    """
    if unit_count < 1:
        raise AMCValidationError("unit_count must be >= 1.")

    unit_price = _q(_d(base_price))
    gst_rate = _q(_d(gst_rate_pct))
    promo_pct = _q(_d(promo_discount_pct))
    loyalty_pct = _q(_d(loyalty_discount_pct))

    if unit_price <= ZERO:
        raise AMCValidationError("base_price must be positive.")
    if gst_rate < ZERO or gst_rate > Decimal('28.00'):
        raise AMCValidationError("gst_rate_pct must be between 0.00 and 28.00.")

    gross_amount = _q(unit_price * Decimal(unit_count))
    multi_unit_discount_pct = get_multi_unit_discount_pct(unit_count)
    multi_unit_discount = _q(gross_amount * multi_unit_discount_pct / HUNDRED)
    after_multi_unit = gross_amount - multi_unit_discount

    loyalty_discount = _q(after_multi_unit * loyalty_pct / HUNDRED)
    after_loyalty = after_multi_unit - loyalty_discount

    promo_discount = _q(after_loyalty * promo_pct / HUNDRED)
    taxable_amount = max(ZERO, _q(after_loyalty - promo_discount))

    gst_amount = _q(taxable_amount * gst_rate / HUNDRED)
    cgst_amount = _q(gst_amount / Decimal('2'))
    sgst_amount = _q(gst_amount - cgst_amount)
    total_payable = _q(taxable_amount + gst_amount)

    return {
        'unit_count': unit_count,
        'unit_base_price': unit_price,
        'gross_amount': gross_amount,
        'multi_unit_discount_pct': multi_unit_discount_pct,
        'multi_unit_discount': multi_unit_discount,
        'loyalty_discount_pct': loyalty_pct,
        'loyalty_discount': loyalty_discount,
        'promo_discount_pct': promo_pct,
        'promo_discount': promo_discount,
        'total_discount': _q(multi_unit_discount + loyalty_discount + promo_discount),
        'taxable_amount': taxable_amount,
        'gst_rate_pct': gst_rate,
        'cgst_amount': cgst_amount,
        'sgst_amount': sgst_amount,
        'gst_amount': gst_amount,
        'total_payable': total_payable,
    }


def serialize_pricing_dict(pricing: dict) -> dict:
    """Converts Decimal values in a pricing dictionary to float for JSON API output."""
    out = {}
    for key, value in pricing.items():
        if isinstance(value, Decimal):
            out[key] = float(value)
        else:
            out[key] = value
    return out


def calculate_upgrade_differential(
    subscription,
    new_plan,
    as_of_date: date = None,
) -> dict:
    """
    Computes mid-term upgrade price differential from current subscription to new_plan.
    Credits the lesser of remaining time value or unconsumed visit value.
    """
    ref_date = as_of_date or today_utc()
    start_date = subscription.start_date
    end_date = subscription.end_date
    total_days = max(1, (end_date - start_date).days)

    if ref_date <= start_date:
        remaining_days = total_days
    elif ref_date >= end_date:
        remaining_days = 0
    else:
        remaining_days = (end_date - ref_date).days

    time_remaining_ratio = Decimal(remaining_days) / Decimal(total_days)
    visits_total = max(1, int(subscription.visits_total or 1))
    visits_remaining = max(0, int(subscription.visits_remaining or 0))
    visit_remaining_ratio = Decimal(visits_remaining) / Decimal(visits_total)

    credit_ratio = min(time_remaining_ratio, visit_remaining_ratio)
    current_taxable_paid = max(ZERO, _q(_d(subscription.total_paid) - _d(subscription.gst_paid)))
    unused_credit_taxable = _q(current_taxable_paid * credit_ratio)

    new_plan_prorata_taxable = _q(_d(new_plan.base_price) * time_remaining_ratio)
    differential_taxable = max(ZERO, _q(new_plan_prorata_taxable - unused_credit_taxable))

    gst_rate = _q(_d(new_plan.gst_rate_pct))
    differential_gst = _q(differential_taxable * gst_rate / HUNDRED)
    total_differential_payable = _q(differential_taxable + differential_gst)

    return {
        'remaining_days': remaining_days,
        'total_days': total_days,
        'unused_credit_taxable': unused_credit_taxable,
        'new_plan_prorata_taxable': new_plan_prorata_taxable,
        'differential_taxable': differential_taxable,
        'gst_rate_pct': gst_rate,
        'differential_gst': differential_gst,
        'total_differential_payable': total_differential_payable,
    }


def calculate_prorated_cancellation_refund(
    subscription,
    as_of_date: date = None,
    cancellation_fee_pct: Decimal = DEFAULT_CANCELLATION_FEE_PCT,
) -> dict:
    """
    Computes mid-term pro-rata cancellation refund factoring in BOTH:
      1) Elapsed contract days vs total days
      2) Consumed visits vs included visits (subtracting non-refundable visit value)

    Rules:
      - If cancelled on/before start_date with 0 visits consumed -> 100% refund (0 fee).
      - Otherwise eligible taxable refund = min(time_based_remaining_value, visit_based_remaining_value),
        minus cancellation fee (default 5%), plus proportional GST credit note.
    """
    ref_date = as_of_date or today_utc()
    start_date = subscription.start_date
    end_date = subscription.end_date
    total_days = max(1, (end_date - start_date).days)

    if ref_date <= start_date:
        elapsed_days = 0
        remaining_days = total_days
    elif ref_date >= end_date:
        elapsed_days = total_days
        remaining_days = 0
    else:
        elapsed_days = (ref_date - start_date).days
        remaining_days = total_days - elapsed_days

    total_paid = _q(_d(subscription.total_paid))
    gst_paid = _q(_d(subscription.gst_paid))
    taxable_paid = max(ZERO, _q(total_paid - gst_paid))

    visits_total = max(1, int(subscription.visits_total or 1))
    visits_remaining = max(0, int(subscription.visits_remaining or 0))
    visits_consumed = max(0, visits_total - visits_remaining)

    time_remaining_ratio = Decimal(remaining_days) / Decimal(total_days)
    time_based_value = _q(taxable_paid * time_remaining_ratio)

    per_visit_value = _q(taxable_paid / Decimal(visits_total))
    consumed_visits_deduction = min(taxable_paid, _q(per_visit_value * Decimal(visits_consumed)))
    visit_based_remaining_value = max(ZERO, _q(taxable_paid - consumed_visits_deduction))

    # Full cooling-off refund if zero days elapsed AND zero visits used
    if elapsed_days == 0 and visits_consumed == 0:
        return {
            'as_of_date': ref_date.isoformat(),
            'elapsed_days': elapsed_days,
            'remaining_days': remaining_days,
            'total_days': total_days,
            'visits_total': visits_total,
            'visits_consumed': visits_consumed,
            'visits_remaining': visits_remaining,
            'per_visit_value': per_visit_value,
            'consumed_visits_deduction': ZERO,
            'time_based_value': taxable_paid,
            'visit_based_remaining_value': taxable_paid,
            'cancellation_fee_pct': ZERO,
            'cancellation_fee': ZERO,
            'net_taxable_refund': taxable_paid,
            'gst_refund': gst_paid,
            'total_refund': total_paid,
        }

    gross_eligible_taxable = min(time_based_value, visit_based_remaining_value)
    fee_pct = _q(_d(cancellation_fee_pct))
    cancellation_fee = _q(gross_eligible_taxable * fee_pct / HUNDRED)
    net_taxable_refund = max(ZERO, _q(gross_eligible_taxable - cancellation_fee))

    effective_gst_ratio = (gst_paid / taxable_paid) if taxable_paid > ZERO else ZERO
    gst_refund = _q(net_taxable_refund * effective_gst_ratio)
    total_refund = min(total_paid, _q(net_taxable_refund + gst_refund))

    return {
        'as_of_date': ref_date.isoformat(),
        'elapsed_days': elapsed_days,
        'remaining_days': remaining_days,
        'total_days': total_days,
        'visits_total': visits_total,
        'visits_consumed': visits_consumed,
        'visits_remaining': visits_remaining,
        'per_visit_value': per_visit_value,
        'consumed_visits_deduction': consumed_visits_deduction,
        'time_based_value': time_based_value,
        'visit_based_remaining_value': visit_based_remaining_value,
        'cancellation_fee_pct': fee_pct,
        'cancellation_fee': cancellation_fee,
        'net_taxable_refund': net_taxable_refund,
        'gst_refund': gst_refund,
        'total_refund': total_refund,
    }
