"""
FIXCONNECT - Pure Warranty Claims Arbitration & Reserve Adequacy Engine
Provides deterministic root-cause repeat-defect clustering by appliance category &
symptom similarity, Decimal fault-split liability arbitration, and reserve solvency
adequacy modeling. Zero DB side effects.
"""

import csv
import io
import re
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable

from backend.domains.warranty_claims_hub.validators import MAX_TECH_LIABILITY_PCT

TWO = Decimal('0.01')
ZERO = Decimal('0.00')
HUNDRED = Decimal('100.00')

_STOPWORDS = frozenset({
    'the', 'is', 'are', 'was', 'not', 'no', 'and', 'or', 'in', 'on', 'at', 'of',
    'to', 'for', 'with', 'after', 'before', 'days', 'day', 'again', 'still',
    'issue', 'problem', 'repair', 'service', 'unit', 'appliance', 'broken',
})

_SYMPTOM_SYNONYM_GROUPS = {
    'cooling_loss': ('cool', 'cooling', 'cold', 'chill', 'chilling', 'warm', 'freeze', 'frost'),
    'water_leak': ('leak', 'leaking', 'leakage', 'drip', 'dripping', 'water', 'overflow'),
    'power_fault': ('power', 'dead', 'trip', 'tripping', 'short', 'spark', 'voltage', 'turn'),
    'abnormal_noise': ('noise', 'noisy', 'loud', 'vibrat', 'vibration', 'rattle', 'rattling', 'hum'),
    'compressor_refrigerant': ('compressor', 'gas', 'refrigerant', 'pressure', 'coil', 'condenser'),
    'pcb_control_fault': ('pcb', 'board', 'sensor', 'thermostat', 'display', 'error', 'relay'),
    'spin_drain_fault': ('spin', 'spinning', 'drain', 'draining', 'drum', 'motor', 'pump', 'belt'),
    'heating_fault': ('heat', 'heating', 'hot', 'element', 'magnetron', 'ignite', 'ignition'),
}


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO, rounding=ROUND_HALF_UP)


def _dec(val) -> Decimal:
    return Decimal(str(val))


def _extract_parts(symptom: str) -> tuple[set[str], set[str]]:
    """Returns (canonical_fault_families, raw_meaningful_tokens)."""
    raw_text = (symptom or '').lower()
    # Preserve canonical tags if passed from normalized_symptom (e.g., cooling_loss+compressor_refrigerant:ac)
    canonical = set()
    for group_key in _SYMPTOM_SYNONYM_GROUPS:
        if group_key in raw_text:
            canonical.add(group_key)

    words = re.findall(r'[a-z0-9]+', raw_text)
    tokens = {w for w in words if len(w) >= 2 and w not in _STOPWORDS}
    for group_key, keywords in _SYMPTOM_SYNONYM_GROUPS.items():
        if any(w in keywords or any(w.startswith(k) for k in keywords) for w in tokens):
            canonical.add(group_key)
    return canonical, tokens


def extract_symptom_tokens(symptom: str) -> set[str]:
    """Tokenizes symptom text and enriches with canonical fault-family tags."""
    canonical, tokens = _extract_parts(symptom)
    return tokens | canonical


def normalize_symptom(symptom: str) -> str:
    """Produces a deterministic canonical symptom signature for clustering."""
    canonical_set, token_set = _extract_parts(symptom)
    canonical = sorted(canonical_set)
    if canonical:
        base = '+'.join(canonical)
        extra = [
            t for t in sorted(token_set)
            if not any(t.startswith(k) for g in canonical for k in _SYMPTOM_SYNONYM_GROUPS[g])
        ]
        return f"{base}:{','.join(extra[:3])}" if extra else base
    return '_'.join(sorted(token_set)[:5]) or 'general_repeat_defect'


def compute_symptom_similarity(symptom_a: str, symptom_b: str) -> float:
    """
    Computes weighted similarity in [0.0, 1.0], prioritizing shared canonical
    fault families (70%) alongside lexical token overlap (30%).
    """
    canon_a, raw_a = _extract_parts(symptom_a)
    canon_b, raw_b = _extract_parts(symptom_b)
    if not (canon_a or raw_a) or not (canon_b or raw_b):
        return 0.0

    raw_union = len(raw_a | raw_b)
    raw_sim = (len(raw_a & raw_b) / raw_union) if raw_union else 0.0

    if canon_a and canon_b:
        canon_union = len(canon_a | canon_b)
        canon_sim = len(canon_a & canon_b) / canon_union if canon_union else 0.0
        return round((0.70 * canon_sim) + (0.30 * raw_sim), 4)
    if canon_a or canon_b:
        return round(0.30 * raw_sim, 4)
    return round(raw_sim, 4)


def classify_cluster_severity(claim_count: int, avg_days_since_repair: float) -> str:
    """Classifies cluster severity from repeat claim volume and early failure velocity."""
    cnt = int(claim_count)
    avg_days = float(avg_days_since_repair)
    if cnt >= 5 or (cnt >= 3 and avg_days <= 7.0):
        return 'CRITICAL'
    if cnt >= 3 or (cnt >= 2 and avg_days <= 5.0):
        return 'HIGH'
    if cnt == 2:
        return 'MODERATE'
    return 'LOW'


def match_best_cluster(
    appliance_category: str,
    symptom: str,
    existing_clusters: Iterable[dict],
    threshold: float = 0.40,
) -> dict | None:
    """Finds the closest active RepeatDefectCluster within the same appliance category."""
    cat = str(appliance_category or '').strip().upper()
    norm_target = normalize_symptom(symptom)
    best_match = None
    best_score = 0.0

    for cluster in existing_clusters:
        if str(cluster.get('appliance_category') or '').upper() != cat:
            continue
        if str(cluster.get('status') or '').upper() == 'RESOLVED':
            continue
        c_sym = str(cluster.get('normalized_symptom') or '')
        if c_sym == norm_target:
            return {**cluster, 'similarity_score': 1.0}
        score = compute_symptom_similarity(symptom, c_sym.replace('+', ' ').replace(':', ' ').replace(',', ' '))
        if score >= threshold and score > best_score:
            best_score = score
            best_match = {**cluster, 'similarity_score': score}
    return best_match


def arbitrate_liability_split(
    estimated_revisit_cost_inr: Decimal,
    fault_party: str,
    days_since_repair: int,
    prior_repeat_count: int = 0,
    has_oem_batch_defect: bool = False,
    customer_tamper_evidence: bool = False,
    custom_tech_pct: Decimal | None = None,
) -> dict:
    """
    Splits internal revisit rework cost across:
    - Technician workmanship chargeback (capped at 75.00%)
    - OEM spare part RMA recovery
    - Platform warranty reserve pool
    - Customer misuse exclusion flag
    Guarantees percentages sum to 100.00% and customer doorstep fee remains INR 0.00.
    """
    cost = _q(_dec(estimated_revisit_cost_inr))
    if cost < ZERO:
        raise ValueError("estimated_revisit_cost_inr cannot be negative")

    effective_party = fault_party
    if customer_tamper_evidence:
        effective_party = 'CUSTOMER_MISUSE'
    elif has_oem_batch_defect:
        effective_party = 'OEM_SPARE_PART'

    tech_pct = ZERO
    oem_pct = ZERO
    reserve_pct = HUNDRED
    misuse_pct = ZERO

    if effective_party == 'CUSTOMER_MISUSE':
        tech_pct = ZERO
        oem_pct = ZERO
        reserve_pct = ZERO
        misuse_pct = HUNDRED
        rationale = "Customer misuse / external tampering confirmed; technician protected from chargeback; revisit inspection remains INR 0."
    elif effective_party == 'OEM_SPARE_PART':
        tech_pct = ZERO
        oem_pct = Decimal('85.00')
        reserve_pct = Decimal('15.00')
        misuse_pct = ZERO
        rationale = "Defective OEM spare part batch; 85% routed to OEM RMA recovery and 15% logistics absorbed by warranty reserve."
    elif effective_party == 'SHARED_FAULT':
        base_tech = Decimal('35.00') if custom_tech_pct is None else min(Decimal('40.00'), _q(_dec(custom_tech_pct)))
        tech_pct = base_tech
        oem_pct = Decimal('40.00')
        reserve_pct = _q(HUNDRED - tech_pct - oem_pct)
        misuse_pct = ZERO
        rationale = f"Shared workmanship + part defect: {tech_pct}% tech chargeback, 40% OEM recovery, {reserve_pct}% reserve."
    else:  # TECHNICIAN_WORKMANSHIP
        if custom_tech_pct is not None:
            tech_pct = min(MAX_TECH_LIABILITY_PCT, _q(_dec(custom_tech_pct)))
        else:
            if days_since_repair <= 7:
                base = Decimal('60.00')
            elif days_since_repair <= 15:
                base = Decimal('45.00')
            else:
                base = Decimal('30.00')
            repeat_surcharge = Decimal('10.00') * min(2, max(0, int(prior_repeat_count)))
            tech_pct = min(MAX_TECH_LIABILITY_PCT, base + repeat_surcharge)
        oem_pct = ZERO
        reserve_pct = _q(HUNDRED - tech_pct)
        misuse_pct = ZERO
        rationale = (
            f"Workmanship repeat failure at day {days_since_repair} "
            f"(prior repeats={prior_repeat_count}): {tech_pct}% tech rework chargeback (cap 75%), "
            f"{reserve_pct}% absorbed by warranty reserve."
        )

    tech_amt = _q(cost * tech_pct / HUNDRED)
    oem_amt = _q(cost * oem_pct / HUNDRED)
    misuse_amt = _q(cost * misuse_pct / HUNDRED)
    reserve_amt = _q(cost - tech_amt - oem_amt - misuse_amt)

    return {
        'effective_fault_party': effective_party,
        'tech_liability_pct': tech_pct,
        'oem_liability_pct': oem_pct,
        'reserve_liability_pct': reserve_pct,
        'customer_misuse_pct': misuse_pct,
        'tech_chargeback_inr': tech_amt,
        'oem_recovery_inr': oem_amt,
        'reserve_drawdown_inr': reserve_amt,
        'customer_misuse_flagged_inr': misuse_amt,
        'customer_inspection_fee_inr': ZERO,
        'customer_labor_fee_inr': ZERO,
        'rationale': rationale,
    }


def calculate_reserve_adequacy(
    current_balance_inr: Decimal,
    committed_liability_inr: Decimal,
    minimum_solvency_floor_inr: Decimal,
    avg_monthly_burn_inr: Decimal = ZERO,
    open_claims_count: int = 0,
    avg_claim_cost_inr: Decimal = Decimal('650.00'),
) -> dict:
    """Computes warranty reserve solvency status, runway months, and recommended top-up."""
    curr = _q(_dec(current_balance_inr))
    committed = _q(_dec(committed_liability_inr))
    floor = _q(_dec(minimum_solvency_floor_inr))
    burn = _q(_dec(avg_monthly_burn_inr))
    avg_cost = _q(_dec(avg_claim_cost_inr))

    net_free = _q(curr - committed)
    projected_open = _q(Decimal(max(0, int(open_claims_count))) * avg_cost)
    solvency_ratio = round(float(curr / floor), 4) if floor > ZERO else 99.99
    target_buffer = _q(floor * Decimal('1.25'))

    if burn > ZERO:
        runway_months = round(float(max(ZERO, net_free) / burn), 2)
    else:
        runway_months = 99.0

    if curr < floor or net_free < ZERO:
        solvency_status = 'UNDERFUNDED'
    elif solvency_ratio < 1.25 or net_free < projected_open:
        solvency_status = 'WATCH'
    else:
        solvency_status = 'SOLVENT'

    recommended_top_up = max(ZERO, _q(target_buffer - net_free))
    if solvency_status == 'SOLVENT' and net_free >= projected_open:
        recommended_top_up = ZERO

    return {
        'current_balance_inr': float(curr),
        'committed_liability_inr': float(committed),
        'net_free_balance_inr': float(net_free),
        'minimum_solvency_floor_inr': float(floor),
        'projected_open_liability_inr': float(projected_open),
        'solvency_ratio': solvency_ratio,
        'coverage_runway_months': runway_months,
        'solvency_status': solvency_status,
        'recommended_top_up_inr': float(recommended_top_up),
    }


def export_arbitration_csv_text(
    dispatches: Iterable[dict],
    chargebacks_by_dispatch: dict[int, dict],
) -> str:
    """Generates a CSV ledger of free revisit dispatches and chargeback arbitration."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        'dispatch_code',
        'original_booking_id',
        'appliance_category',
        'days_since_repair',
        'inspection_fee_inr',
        'labor_fee_inr',
        'estimated_revisit_cost_inr',
        'fault_party',
        'tech_liability_pct',
        'oem_liability_pct',
        'reserve_liability_pct',
        'dispatch_status',
        'chargeback_code',
        'chargeback_status',
        'chargeback_amount_inr',
        'adjudicated_amount_inr',
    ])
    for d in dispatches:
        cb = chargebacks_by_dispatch.get(d['id']) or {}
        writer.writerow([
            d.get('dispatch_code', ''),
            d.get('original_booking_id', ''),
            d.get('appliance_category', ''),
            d.get('days_since_repair', 0),
            f"{float(d.get('inspection_fee_inr', 0.0)):.2f}",
            f"{float(d.get('labor_fee_inr', 0.0)):.2f}",
            f"{float(d.get('estimated_revisit_cost_inr', 0.0)):.2f}",
            d.get('fault_party', ''),
            f"{float(d.get('tech_liability_pct', 0.0)):.2f}",
            f"{float(d.get('oem_liability_pct', 0.0)):.2f}",
            f"{float(d.get('reserve_liability_pct', 0.0)):.2f}",
            d.get('dispatch_status', ''),
            cb.get('chargeback_code', ''),
            cb.get('status', ''),
            f"{float(cb['chargeback_amount_inr']):.2f}" if cb.get('chargeback_amount_inr') is not None else '',
            f"{float(cb['adjudicated_amount_inr']):.2f}" if cb.get('adjudicated_amount_inr') is not None else '',
        ])
    return buf.getvalue()
