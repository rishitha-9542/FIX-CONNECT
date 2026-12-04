"""
FIXCONNECT - Insurance Underwriting, Depreciation, Fraud Scoring & OEM RMA Engine
"""

from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Any, Tuple


TIER_CONFIG: Dict[str, Dict[str, Any]] = {
    'STANDARD_EXTENDED': {
        'base_rate_pct': Decimal('0.045'),
        'deductible_pct': Decimal('10.00'),
        'waiting_period_days': 30,
        'coverage_cap_multiplier': Decimal('0.80'),
        'covers_adp': False,
    },
    'COMPREHENSIVE_ADP': {
        'base_rate_pct': Decimal('0.075'),
        'deductible_pct': Decimal('5.00'),
        'waiting_period_days': 15,
        'coverage_cap_multiplier': Decimal('0.90'),
        'covers_adp': True,
    },
    'ZERO_DEP_VIP': {
        'base_rate_pct': Decimal('0.105'),
        'deductible_pct': Decimal('0.00'),
        'waiting_period_days': 7,
        'coverage_cap_multiplier': Decimal('1.00'),
        'covers_adp': True,
    },
}

CATEGORY_RISK_LOAD: Dict[str, Decimal] = {
    'AC': Decimal('1.15'),
    'REFRIGERATOR': Decimal('1.00'),
    'WASHING_MACHINE': Decimal('1.10'),
    'TV': Decimal('1.25'),
    'MICROWAVE': Decimal('0.95'),
    'RO_PURIFIER': Decimal('1.05'),
    'LAPTOP': Decimal('1.35'),
    'GEYSER': Decimal('0.95'),
}

CLAIM_TRANSITIONS = {
    'SUBMITTED': ('UNDER_REVIEW', 'SURVEY_REQUIRED', 'APPROVED', 'REJECTED'),
    'UNDER_REVIEW': ('SURVEY_REQUIRED', 'APPROVED', 'REJECTED'),
    'SURVEY_REQUIRED': ('UNDER_REVIEW', 'APPROVED', 'REJECTED'),
    'APPROVED': ('SETTLED', 'REJECTED'),
    'REJECTED': (),
    'SETTLED': (),
}

RMA_TRANSITIONS = {
    'INITIATED': ('PICKUP_SCHEDULED', 'IN_TRANSIT_TO_OEM'),
    'PICKUP_SCHEDULED': ('IN_TRANSIT_TO_OEM',),
    'IN_TRANSIT_TO_OEM': ('OEM_INSPECTING', 'APPROVED_CREDIT', 'REJECTED_BY_OEM', 'REPLACED'),
    'OEM_INSPECTING': ('APPROVED_CREDIT', 'REJECTED_BY_OEM', 'REPLACED'),
    'APPROVED_CREDIT': (),
    'REJECTED_BY_OEM': (),
    'REPLACED': (),
}


def compute_policy_quote(
    *,
    appliance_category: str,
    invoice_value: Decimal,
    purchase_date: date,
    start_date: date,
    coverage_tier: str,
    term_years: int = 1,
) -> Dict[str, Any]:
    """Calculates annual/term premium, waiting period, deductible & total coverage limit."""
    cfg = TIER_CONFIG[coverage_tier]
    risk_factor = CATEGORY_RISK_LOAD.get(appliance_category, Decimal('1.00'))

    age_days = max(0, (start_date - purchase_date).days)
    age_surcharge = Decimal('1.00')
    if age_days > 1095:
        age_surcharge = Decimal('1.25')
    elif age_days > 365:
        age_surcharge = Decimal('1.12')

    annual_premium = (
        invoice_value * cfg['base_rate_pct'] * risk_factor * age_surcharge
    ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    multi_year_discount = Decimal('1.00')
    if term_years == 2:
        multi_year_discount = Decimal('0.92')
    elif term_years >= 3:
        multi_year_discount = Decimal('0.85')

    total_premium = (annual_premium * Decimal(term_years) * multi_year_discount).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP
    )
    coverage_limit = (invoice_value * cfg['coverage_cap_multiplier']).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP
    )
    end_date = start_date + timedelta(days=365 * term_years)

    return {
        'annual_premium': annual_premium,
        'total_premium': total_premium,
        'coverage_limit': coverage_limit,
        'deductible_pct': cfg['deductible_pct'],
        'waiting_period_days': cfg['waiting_period_days'],
        'covers_adp': cfg['covers_adp'],
        'end_date': end_date,
    }


def compute_depreciation_rate(purchase_date: date, incident_date: date, coverage_tier: str) -> Decimal:
    """Returns age-based depreciation percentage (0.00 to 0.50)."""
    age_years = max(0.0, (incident_date - purchase_date).days / 365.25)
    if coverage_tier == 'ZERO_DEP_VIP' and age_years <= 3.0:
        return Decimal('0.00')

    if age_years <= 1.0:
        return Decimal('0.10')
    if age_years <= 2.0:
        return Decimal('0.20')
    if age_years <= 3.0:
        return Decimal('0.30')
    if age_years <= 5.0:
        return Decimal('0.40')
    return Decimal('0.50')


def score_claim_and_payout(
    *,
    policy_start_date: date,
    purchase_date: date,
    waiting_period_days: int,
    coverage_tier: str,
    deductible_pct: Decimal,
    remaining_coverage: Decimal,
    incident_date: date,
    claimed_amount: Decimal,
    prior_claims_count: int = 0,
    prior_rejected_count: int = 0,
) -> Dict[str, Any]:
    """Computes depreciation, deductible, net payout & fraud heuristic score (0..100)."""
    dep_rate = compute_depreciation_rate(purchase_date, incident_date, coverage_tier)
    depreciation_deducted = (claimed_amount * dep_rate).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    after_dep = max(Decimal('0.00'), claimed_amount - depreciation_deducted)

    deductible_amount = (after_dep * (deductible_pct / Decimal('100.00'))).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP
    )
    eligible_payout = max(Decimal('0.00'), after_dep - deductible_amount)
    capped_payout = min(eligible_payout, remaining_coverage)

    risk = 10.0
    days_since_start = (incident_date - policy_start_date).days
    if days_since_start <= waiting_period_days + 14:
        risk += 28.0
    if remaining_coverage > Decimal('0.00') and (claimed_amount / remaining_coverage) >= Decimal('0.75'):
        risk += 22.0
    if prior_claims_count >= 2:
        risk += 18.0
    if prior_rejected_count >= 1:
        risk += 25.0
    if claimed_amount >= Decimal('15000.00'):
        risk += 12.0

    fraud_risk_score = round(min(100.0, risk), 2)
    initial_status = 'SURVEY_REQUIRED' if fraud_risk_score >= 60.0 or capped_payout >= Decimal('12000.00') else 'UNDER_REVIEW'

    return {
        'depreciation_rate': float(dep_rate),
        'depreciation_deducted': depreciation_deducted,
        'deductible_amount': deductible_amount,
        'approved_payout': capped_payout,
        'fraud_risk_score': fraud_risk_score,
        'initial_status': initial_status,
    }


def can_transition_claim(current_status: str, target_status: str) -> Tuple[bool, str]:
    allowed = CLAIM_TRANSITIONS.get(current_status, ())
    if target_status not in allowed:
        return False, f"Cannot transition claim from {current_status} to {target_status}"
    return True, "OK"


def can_transition_rma(current_status: str, target_status: str) -> Tuple[bool, str]:
    allowed = RMA_TRANSITIONS.get(current_status, ())
    if target_status not in allowed:
        return False, f"Cannot transition RMA order from {current_status} to {target_status}"
    return True, "OK"
