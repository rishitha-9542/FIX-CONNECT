"""
FIXCONNECT - Appliance Lifecycle Health, BER (Beyond Economical Repair) & Trade-In Engine
"""

from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import hashlib

TWO = Decimal('0.01')
FOUR = Decimal('0.0001')
ZERO = Decimal('0.00')
BER_RATIO_THRESHOLD = Decimal('0.5000')

CATEGORY_EXPECTED_LIFE_YEARS = {
    'AIR_CONDITIONER': 10,
    'REFRIGERATOR': 12,
    'WASHING_MACHINE': 9,
    'WATER_PURIFIER': 7,
    'GEYSER': 8,
    'MICROWAVE': 8,
}

EWASTE_BONUS_BY_CATEGORY = {
    'AIR_CONDITIONER': Decimal('1500.00'),
    'REFRIGERATOR': Decimal('1200.00'),
    'WASHING_MACHINE': Decimal('900.00'),
    'WATER_PURIFIER': Decimal('450.00'),
    'GEYSER': Decimal('400.00'),
    'MICROWAVE': Decimal('350.00'),
}

WATER_SENSITIVE_CATEGORIES = {'WASHING_MACHINE', 'WATER_PURIFIER', 'GEYSER'}


def _q2(val: Decimal) -> Decimal:
    return val.quantize(TWO, rounding=ROUND_HALF_UP)


def compute_appliance_health_score(
    device_category: str,
    purchase_date: date,
    last_serviced_on: date | None = None,
    service_count: int = 0,
    water_tds_ppm: int | None = None,
    as_of: date | None = None,
) -> int:
    """Computes normalized 0-100 health score factoring age, maintenance cadence, and water TDS hardness."""
    today = as_of or datetime.now(timezone.utc).date()
    cat = (device_category or 'AIR_CONDITIONER').strip().upper()
    life_years = CATEGORY_EXPECTED_LIFE_YEARS.get(cat, 10)
    age_years = max(0.0, (today - purchase_date).days / 365.25)

    score = 100.0
    score -= min(45.0, (age_years / max(1, life_years)) * 45.0)

    anchor = last_serviced_on or purchase_date
    days_since_service = max(0, (today - anchor).days)
    if days_since_service > 180:
        score -= min(20.0, ((days_since_service - 180) / 30.0) * 3.0)

    if cat in WATER_SENSITIVE_CATEGORIES and water_tds_ppm is not None and water_tds_ppm > 450:
        score -= min(15.0, ((water_tds_ppm - 450) / 100.0) * 4.0)

    if service_count >= 5:
        score -= min(15.0, (service_count - 4) * 2.5)

    return max(5, min(100, int(round(score))))


def evaluate_ber_and_trade_in(
    appliance,
    proposed_repair_cost=ZERO,
    as_of: date | None = None,
) -> dict:
    """
    Evaluates Beyond Economical Repair (BER) ratio and certified e-waste/trade-in value.
    Depreciates original purchase_price over category lifespan down to a 10% salvage floor.
    BER is triggered when cumulative_repair_spend + proposed_repair_cost >= 50% of depreciated value.
    """
    today = as_of or datetime.now(timezone.utc).date()
    cat = (appliance.device_category or 'AIR_CONDITIONER').strip().upper()
    life_years = Decimal(str(CATEGORY_EXPECTED_LIFE_YEARS.get(cat, 10)))
    age_dec = Decimal(str(max(0, (today - appliance.purchase_date).days))) / Decimal('365.25')
    age_rounded = age_dec.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)

    orig_price = Decimal(str(appliance.purchase_price or 0))
    dep_fraction = min(Decimal('0.90'), (age_dec / life_years) * Decimal('0.85'))
    depreciated_value = max(_q2(orig_price * Decimal('0.10')), _q2(orig_price * (Decimal('1.00') - dep_fraction)))

    prior_spend = Decimal(str(appliance.cumulative_repair_spend or 0))
    proposed = Decimal(str(proposed_repair_cost or 0))
    projected_tco = _q2(prior_spend + proposed)

    ratio = (projected_tco / depreciated_value).quantize(FOUR, rounding=ROUND_HALF_UP) if depreciated_value > ZERO else Decimal('1.0000')
    ber_triggered = ratio >= BER_RATIO_THRESHOLD

    health_factor = Decimal(str(max(20, int(appliance.health_score or 50)))) / Decimal('100.00')
    trade_in_value = _q2(depreciated_value * Decimal('0.55') * health_factor)
    ewaste_bonus = EWASTE_BONUS_BY_CATEGORY.get(cat, Decimal('500.00'))
    total_credit = _q2(trade_in_value + ewaste_bonus)

    cert_payload = f"{appliance.passport_code}|{appliance.serial_number}|{today.isoformat()}|{total_credit}"
    cert_hash = hashlib.sha256(cert_payload.encode('utf-8')).hexdigest()

    return {
        'age_years': age_rounded,
        'depreciated_replacement_value': depreciated_value,
        'cumulative_repair_spend': prior_spend,
        'proposed_repair_cost': _q2(proposed),
        'projected_total_repair_cost': projected_tco,
        'repair_to_value_ratio': ratio,
        'ber_triggered': ber_triggered,
        'recommendation': 'REPLACE_AND_TRADE_IN' if ber_triggered else 'REPAIR_ECONOMICAL',
        'trade_in_value': trade_in_value,
        'ewaste_recycling_bonus': ewaste_bonus,
        'total_credit': total_credit,
        'certificate_hash': cert_hash,
    }
