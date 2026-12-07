"""
FIXCONNECT - Deterministic Promotional Campaign Quote & Eligibility Engine
Pure Decimal calculations enforcing time window, geo/category allowlists,
min order threshold, global/per-customer caps, and budget depletion rules.
"""

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import json
from typing import Any


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _to_decimal(val: Any, default: str = '0.00') -> Decimal:
    if val is None:
        return Decimal(default)
    return Decimal(str(val)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def _extract_attr(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _parse_allowlist(obj: Any, list_attr: str, json_attr: str) -> list[str]:
    direct = _extract_attr(obj, list_attr, None)
    if isinstance(direct, list):
        return [str(x).strip() for x in direct if str(x).strip()]
    raw_json = _extract_attr(obj, json_attr, None)
    if isinstance(raw_json, str) and raw_json.strip():
        try:
            parsed = json.loads(raw_json)
            if isinstance(parsed, list):
                return [str(x).strip() for x in parsed if str(x).strip()]
        except (TypeError, ValueError):
            return []
    return []


def build_campaign_spec_from_loyalty_coupon(coupon_code: str, coupon_info: dict) -> dict:
    """
    Translates a static coupon entry from CustomerLoyaltyRewardsService.ACTIVE_COUPONS
    into a PromoCampaign specification without duplicating coupon constants.
    """
    code_clean = str(coupon_code).strip().upper()
    desc = str(coupon_info.get('description') or code_clean).strip()
    combined = f"{code_clean.lower()} {desc.lower()}"

    if 'welcome' in combined:
        channel = 'NEW_USER'
    elif 'repeat' in combined or 'loyal' in combined:
        channel = 'WINBACK'
    elif 'summer' in combined or 'festival' in combined:
        channel = 'FESTIVAL_SEASON'
    else:
        channel = 'GEO_TARGETED'

    if 'discount_inr' in coupon_info:
        discount_type = 'FLAT_INR'
        discount_value = _to_decimal(coupon_info['discount_inr'])
        max_discount_inr = discount_value
    else:
        discount_type = 'PERCENTAGE'
        discount_value = _to_decimal(coupon_info.get('discount_pct', 0))
        raw_max = coupon_info.get('max_discount_inr')
        max_discount_inr = _to_decimal(raw_max) if raw_max is not None else None

    min_order_inr = _to_decimal(coupon_info.get('min_order_inr', 0))

    return {
        'campaign_code': f"CMP_{code_clean}",
        'coupon_code': code_clean,
        'name': desc[:140],
        'channel': channel,
        'discount_type': discount_type,
        'discount_value': discount_value,
        'max_discount_inr': max_discount_inr,
        'min_order_inr': min_order_inr,
        'allowed_cities': [],
        'allowed_categories': [],
        'total_budget_inr': Decimal('50000.00'),
        'max_global_uses': 500,
        'max_uses_per_customer': 3,
    }


def evaluate_campaign_quote(
    campaign: Any,
    order_amount_inr: Decimal,
    customer_uses_count: int = 0,
    city: str | None = None,
    appliance_category: str | None = None,
    coupon: Any = None,
    now: datetime | None = None,
) -> dict:
    """
    Deterministically validates promotional campaign eligibility and calculates
    the exact INR discount, net payable amount, and post-redemption exhaustion state.
    """
    eval_now = now or _utcnow()
    order_amt = _to_decimal(order_amount_inr)
    campaign_code = _extract_attr(campaign, 'campaign_code', '')
    status = str(_extract_attr(campaign, 'status', '')).upper()
    valid_from = _extract_attr(campaign, 'valid_from')
    valid_to = _extract_attr(campaign, 'valid_to')
    min_order_inr = _to_decimal(_extract_attr(campaign, 'min_order_inr', '0.00'))
    total_budget_inr = _to_decimal(_extract_attr(campaign, 'total_budget_inr', '0.00'))
    consumed_budget_inr = _to_decimal(_extract_attr(campaign, 'consumed_budget_inr', '0.00'))
    remaining_budget_inr = max(Decimal('0.00'), (total_budget_inr - consumed_budget_inr).quantize(Decimal('0.01')))

    max_global_uses = int(_extract_attr(campaign, 'max_global_uses', 0) or 0)
    current_global_uses = int(_extract_attr(campaign, 'current_global_uses', 0) or 0)
    remaining_global_uses = max(0, max_global_uses - current_global_uses)
    max_uses_per_customer = int(_extract_attr(campaign, 'max_uses_per_customer', 1) or 1)

    allowed_cities = _parse_allowlist(campaign, 'allowed_cities', 'allowed_cities_json')
    allowed_categories = _parse_allowlist(campaign, 'allowed_categories', 'allowed_categories_json')

    def _reject(reason_code: str, message: str) -> dict:
        return {
            'eligible': False,
            'reason_code': reason_code,
            'message': message,
            'campaign_code': campaign_code,
            'order_amount_inr': order_amt,
            'discount_inr': Decimal('0.00'),
            'net_payable_inr': order_amt,
            'budget_capped': False,
            'remaining_budget_inr': remaining_budget_inr,
            'remaining_global_uses': remaining_global_uses,
            'will_exhaust_campaign': False,
        }

    if coupon is not None and not bool(_extract_attr(coupon, 'active', True)):
        return _reject('COUPON_INACTIVE', 'This coupon code is currently inactive.')

    if status != 'ACTIVE':
        return _reject('CAMPAIGN_NOT_ACTIVE', f"Campaign is not active (current status: {status}).")

    if valid_from and eval_now < valid_from:
        return _reject('CAMPAIGN_NOT_STARTED', 'Campaign validity window has not started yet.')

    if valid_to and eval_now > valid_to:
        return _reject('CAMPAIGN_EXPIRED', 'Campaign validity window has expired.')

    if max_global_uses > 0 and current_global_uses >= max_global_uses:
        return _reject('GLOBAL_USAGE_CAP_REACHED', 'Campaign global redemption limit has been reached.')

    if max_uses_per_customer > 0 and customer_uses_count >= max_uses_per_customer:
        return _reject(
            'CUSTOMER_USAGE_CAP_REACHED',
            f"Customer has reached the per-customer limit of {max_uses_per_customer} redemption(s).",
        )

    if remaining_budget_inr <= Decimal('0.00'):
        return _reject('BUDGET_DEPLETED', 'Campaign promotional budget has been exhausted.')

    if allowed_cities:
        allowed_city_keys = {c.lower() for c in allowed_cities}
        city_clean = (city or '').strip()
        if not city_clean or city_clean.lower() not in allowed_city_keys:
            return _reject(
                'CITY_NOT_ELIGIBLE',
                f"Campaign is restricted to cities: {', '.join(allowed_cities)}.",
            )

    if allowed_categories:
        allowed_cat_keys = {c.lower() for c in allowed_categories}
        cat_clean = (appliance_category or '').strip()
        if not cat_clean or cat_clean.lower() not in allowed_cat_keys:
            return _reject(
                'CATEGORY_NOT_ELIGIBLE',
                f"Campaign is restricted to appliance categories: {', '.join(allowed_categories)}.",
            )

    if order_amt <= Decimal('0.00'):
        return _reject('INVALID_ORDER_AMOUNT', 'Order amount must be greater than zero.')

    if order_amt < min_order_inr:
        return _reject(
            'MIN_ORDER_NOT_MET',
            f"Minimum order value of INR {min_order_inr} is required.",
        )

    discount_type = str(_extract_attr(campaign, 'discount_type', 'FLAT_INR')).upper()
    discount_value = _to_decimal(_extract_attr(campaign, 'discount_value', '0.00'))
    raw_max_discount = _extract_attr(campaign, 'max_discount_inr', None)
    max_discount_inr = _to_decimal(raw_max_discount) if raw_max_discount is not None else None

    if discount_type == 'PERCENTAGE':
        computed = (order_amt * discount_value / Decimal('100.00')).quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )
        if max_discount_inr is not None and max_discount_inr > Decimal('0.00'):
            computed = min(computed, max_discount_inr)
    else:
        computed = discount_value

    computed = min(computed, order_amt)
    budget_capped = False
    if computed >= remaining_budget_inr:
        if computed > remaining_budget_inr:
            budget_capped = True
        computed = remaining_budget_inr

    discount_inr = computed.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    net_payable_inr = max(
        Decimal('0.00'),
        (order_amt - discount_inr).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
    )

    post_remaining_budget = (remaining_budget_inr - discount_inr).quantize(Decimal('0.01'))
    post_global_uses = current_global_uses + 1
    will_exhaust = (
        post_remaining_budget <= Decimal('0.00')
        or (max_global_uses > 0 and post_global_uses >= max_global_uses)
    )

    return {
        'eligible': True,
        'reason_code': 'ELIGIBLE',
        'message': 'Coupon is eligible and discount calculated.',
        'campaign_code': campaign_code,
        'order_amount_inr': order_amt,
        'discount_inr': discount_inr,
        'net_payable_inr': net_payable_inr,
        'budget_capped': budget_capped,
        'remaining_budget_inr': remaining_budget_inr,
        'post_redemption_remaining_budget_inr': post_remaining_budget,
        'remaining_global_uses': remaining_global_uses,
        'will_exhaust_campaign': will_exhaust,
    }


def is_campaign_exhausted(campaign: Any) -> bool:
    """Checks whether a campaign has depleted its budget or global usage cap."""
    total_budget = _to_decimal(_extract_attr(campaign, 'total_budget_inr', '0.00'))
    consumed_budget = _to_decimal(_extract_attr(campaign, 'consumed_budget_inr', '0.00'))
    max_uses = int(_extract_attr(campaign, 'max_global_uses', 0) or 0)
    current_uses = int(_extract_attr(campaign, 'current_global_uses', 0) or 0)
    if total_budget > Decimal('0.00') and consumed_budget >= total_budget:
        return True
    if max_uses > 0 and current_uses >= max_uses:
        return True
    return False


def compute_campaign_analytics(campaigns: list[Any], redemptions: list[Any]) -> dict:
    """Aggregates campaign ROI, budget utilization, and channel performance metrics."""
    status_counts: dict[str, int] = {}
    channel_stats: dict[str, dict[str, Any]] = {}

    total_budget = Decimal('0.00')
    consumed_budget = Decimal('0.00')

    campaign_by_id = {}
    for cmp in campaigns:
        cmp_id = _extract_attr(cmp, 'id')
        if cmp_id is not None:
            campaign_by_id[cmp_id] = cmp
        st = str(_extract_attr(cmp, 'status', 'DRAFT'))
        status_counts[st] = status_counts.get(st, 0) + 1

        ch = str(_extract_attr(cmp, 'channel', 'OTHER'))
        c_budget = _to_decimal(_extract_attr(cmp, 'total_budget_inr', '0.00'))
        c_consumed = _to_decimal(_extract_attr(cmp, 'consumed_budget_inr', '0.00'))
        total_budget += c_budget
        consumed_budget += c_consumed

        bucket = channel_stats.setdefault(ch, {
            'channel': ch,
            'campaign_count': 0,
            'total_budget_inr': Decimal('0.00'),
            'consumed_budget_inr': Decimal('0.00'),
            'redemptions': 0,
            'gmv_inr': Decimal('0.00'),
            'discount_inr': Decimal('0.00'),
        })
        bucket['campaign_count'] += 1
        bucket['total_budget_inr'] += c_budget
        bucket['consumed_budget_inr'] += c_consumed

    total_gmv = Decimal('0.00')
    total_discount = Decimal('0.00')
    coupon_tally: dict[str, dict[str, Any]] = {}

    for log in redemptions:
        order_amt = _to_decimal(_extract_attr(log, 'order_amount_inr', '0.00'))
        disc_amt = _to_decimal(_extract_attr(log, 'discount_applied_inr', '0.00'))
        total_gmv += order_amt
        total_discount += disc_amt

        cmp_id = _extract_attr(log, 'campaign_id')
        cmp_obj = campaign_by_id.get(cmp_id)
        ch = str(_extract_attr(cmp_obj, 'channel', 'OTHER')) if cmp_obj else 'OTHER'
        if ch in channel_stats:
            channel_stats[ch]['redemptions'] += 1
            channel_stats[ch]['gmv_inr'] += order_amt
            channel_stats[ch]['discount_inr'] += disc_amt

        code = str(_extract_attr(log, 'coupon_code', 'UNKNOWN'))
        c_bucket = coupon_tally.setdefault(code, {
            'coupon_code': code,
            'redemptions': 0,
            'gmv_inr': Decimal('0.00'),
            'discount_inr': Decimal('0.00'),
        })
        c_bucket['redemptions'] += 1
        c_bucket['gmv_inr'] += order_amt
        c_bucket['discount_inr'] += disc_amt

    utilization_pct = (
        float((consumed_budget / total_budget * Decimal('100.00')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
        if total_budget > Decimal('0.00')
        else 0.0
    )
    discount_to_gmv_pct = (
        float((total_discount / total_gmv * Decimal('100.00')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
        if total_gmv > Decimal('0.00')
        else 0.0
    )

    channels_out = []
    for ch_val in sorted(channel_stats.values(), key=lambda x: x['channel']):
        channels_out.append({
            'channel': ch_val['channel'],
            'campaign_count': ch_val['campaign_count'],
            'total_budget_inr': float(ch_val['total_budget_inr']),
            'consumed_budget_inr': float(ch_val['consumed_budget_inr']),
            'redemptions': ch_val['redemptions'],
            'gmv_inr': float(ch_val['gmv_inr']),
            'discount_inr': float(ch_val['discount_inr']),
        })

    top_coupons = sorted(
        (
            {
                'coupon_code': item['coupon_code'],
                'redemptions': item['redemptions'],
                'gmv_inr': float(item['gmv_inr']),
                'discount_inr': float(item['discount_inr']),
            }
            for item in coupon_tally.values()
        ),
        key=lambda x: (-x['redemptions'], -x['gmv_inr']),
    )[:10]

    return {
        'total_campaigns': len(campaigns),
        'active_campaigns': status_counts.get('ACTIVE', 0),
        'exhausted_campaigns': status_counts.get('EXHAUSTED', 0),
        'expired_campaigns': status_counts.get('EXPIRED', 0),
        'status_counts': status_counts,
        'total_budget_inr': float(total_budget),
        'consumed_budget_inr': float(consumed_budget),
        'remaining_budget_inr': float(max(Decimal('0.00'), total_budget - consumed_budget)),
        'budget_utilization_pct': utilization_pct,
        'total_redemptions': len(redemptions),
        'gross_order_value_inr': float(total_gmv),
        'total_discount_inr': float(total_discount),
        'net_revenue_after_discount_inr': float(max(Decimal('0.00'), total_gmv - total_discount)),
        'discount_to_gmv_pct': discount_to_gmv_pct,
        'channel_breakdown': channels_out,
        'top_coupons': top_coupons,
    }


__all__ = [
    'build_campaign_spec_from_loyalty_coupon',
    'evaluate_campaign_quote',
    'is_campaign_exhausted',
    'compute_campaign_analytics',
]
