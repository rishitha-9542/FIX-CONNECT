"""
Unit tests for Warranty Claims Hub Validators, Repeat-Defect Clustering,
Liability Fault-Split Engine, and Reserve Adequacy Calculator.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import pytest

from backend.domains.warranty_claims_hub import claims_arbitration_engine as engine
from backend.domains.warranty_claims_hub.models import TechnicianReworkChargeback
from backend.domains.warranty_claims_hub.validators import (
    MAX_TECH_LIABILITY_PCT,
    WarrantyConflictError,
    WarrantyPolicyError,
    WarrantyValidationError,
    validate_chargeback_adjudication,
    validate_chargeback_appeal_bounds,
    validate_tech_liability_ratio,
    validate_warranty_window,
    validate_zero_fee_revisit_invariant,
)


def test_warranty_window_enforces_30_day_boundaries():
    base = datetime(2026, 11, 1, 10, 0, 0)
    # Day 0 and Day 30 pass
    ok_day0 = validate_warranty_window(base, base)
    assert ok_day0['days_since_repair'] == 0
    assert ok_day0['days_remaining'] == 30

    ok_day30 = validate_warranty_window(base.isoformat(), (base + timedelta(days=30)).isoformat())
    assert ok_day30['days_since_repair'] == 30
    assert ok_day30['days_remaining'] == 0

    # Day 31 rejected
    with pytest.raises(WarrantyPolicyError, match="30-day warranty window expired"):
        validate_warranty_window(base.isoformat(), (base + timedelta(days=31)).isoformat())

    # Claim preceding repair rejected
    with pytest.raises(WarrantyValidationError, match="cannot precede"):
        validate_warranty_window(base.isoformat(), (base - timedelta(days=1)).isoformat())


def test_zero_inspection_and_labor_fee_invariant():
    validate_zero_fee_revisit_invariant({'inspection_fee_inr': 0, 'labor_fee_inr': '0.00'})

    with pytest.raises(WarrantyPolicyError, match="Zero-inspection-fee invariant"):
        validate_zero_fee_revisit_invariant({'inspection_fee_inr': 199.00, 'labor_fee_inr': 0})

    with pytest.raises(WarrantyPolicyError, match="Zero-inspection-fee invariant"):
        validate_zero_fee_revisit_invariant({'inspection_fee_inr': 0, 'labor_fee_inr': 250.00})


def test_technician_liability_ratio_caps_and_fault_party_rules():
    assert validate_tech_liability_ratio('75.00', 'TECHNICIAN_WORKMANSHIP') == MAX_TECH_LIABILITY_PCT
    assert validate_tech_liability_ratio('0.00', 'OEM_SPARE_PART') == Decimal('0.00')

    with pytest.raises(WarrantyPolicyError, match="exceeds statutory cap"):
        validate_tech_liability_ratio('75.01', 'TECHNICIAN_WORKMANSHIP')

    with pytest.raises(WarrantyPolicyError, match="must be 0.00%"):
        validate_tech_liability_ratio('25.00', 'OEM_SPARE_PART')

    with pytest.raises(WarrantyPolicyError, match="must be 0.00%"):
        validate_tech_liability_ratio('10.00', 'CUSTOMER_MISUSE')


def test_chargeback_appeal_bounds_and_adjudication_bounds():
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    cb = TechnicianReworkChargeback(
        chargeback_code='TRC-202612-UNIT01',
        revisit_dispatch_id=1,
        technician_id=4,
        base_rework_cost_inr=Decimal('1000.00'),
        liability_ratio_pct=Decimal('60.00'),
        chargeback_amount_inr=Decimal('600.00'),
        status='ASSESSED',
        rationale='Test rationale',
        appeal_deadline_at=now + timedelta(days=5),
    )

    assert validate_chargeback_appeal_bounds(cb, 'Pressure gauge showed OEM valve leak.', now=now)

    with pytest.raises(WarrantyValidationError, match="between 10 and 1000"):
        validate_chargeback_appeal_bounds(cb, 'Too short', now=now)

    with pytest.raises(WarrantyPolicyError, match="expired"):
        validate_chargeback_appeal_bounds(cb, 'Valid length appeal reason here', now=now + timedelta(days=8))

    cb.status = 'APPEALED'
    with pytest.raises(WarrantyConflictError, match="Only ASSESSED"):
        validate_chargeback_appeal_bounds(cb, 'Duplicate appeal attempt', now=now)

    # Partial adjustment bounded strictly < original 600.00
    adj = validate_chargeback_adjudication(cb, 'PARTIAL_ADJUSTED', adjusted_amount='350.00', notes='Split fault')
    assert adj['next_status'] == 'PARTIAL_ADJUSTED'
    assert adj['adjudicated_amount_inr'] == Decimal('350.00')

    with pytest.raises(WarrantyValidationError, match="strictly less than"):
        validate_chargeback_adjudication(cb, 'PARTIAL_ADJUSTED', adjusted_amount='600.00')

    waived = validate_chargeback_adjudication(cb, 'WAIVED')
    assert waived['adjudicated_amount_inr'] == Decimal('0.00')


def test_symptom_normalization_clustering_and_severity():
    s1 = 'AC not cooling properly after refrigerant refill'
    s2 = 'Air conditioner warm air no chilling after gas service'
    sim = engine.compute_symptom_similarity(s1, s2)
    assert sim >= 0.40

    clusters = [{
        'id': 11,
        'appliance_category': 'AC',
        'normalized_symptom': engine.normalize_symptom(s1),
        'status': 'OPEN',
    }]
    match = engine.match_best_cluster('AC', s2, clusters, threshold=0.35)
    assert match is not None
    assert match['id'] == 11

    assert engine.classify_cluster_severity(1, 10.0) == 'LOW'
    assert engine.classify_cluster_severity(2, 10.0) == 'MODERATE'
    assert engine.classify_cluster_severity(2, 4.0) == 'HIGH'
    assert engine.classify_cluster_severity(3, 6.0) == 'CRITICAL'
    assert engine.classify_cluster_severity(5, 20.0) == 'CRITICAL'


def test_fault_split_arbitration_matrix():
    # Early workmanship repeat -> capped at 75%
    w = engine.arbitrate_liability_split(
        estimated_revisit_cost_inr=Decimal('1000.00'),
        fault_party='TECHNICIAN_WORKMANSHIP',
        days_since_repair=4,
        prior_repeat_count=2,
    )
    assert w['tech_liability_pct'] == Decimal('75.00')
    assert w['reserve_liability_pct'] == Decimal('25.00')
    assert w['tech_chargeback_inr'] == Decimal('750.00')
    assert w['reserve_drawdown_inr'] == Decimal('250.00')
    assert w['customer_inspection_fee_inr'] == Decimal('0.00')

    # OEM defect overrides tech blame
    oem = engine.arbitrate_liability_split(
        estimated_revisit_cost_inr=Decimal('1000.00'),
        fault_party='TECHNICIAN_WORKMANSHIP',
        days_since_repair=4,
        has_oem_batch_defect=True,
    )
    assert oem['effective_fault_party'] == 'OEM_SPARE_PART'
    assert oem['tech_chargeback_inr'] == Decimal('0.00')
    assert oem['oem_recovery_inr'] == Decimal('850.00')
    assert oem['reserve_drawdown_inr'] == Decimal('150.00')

    # Customer tamper -> 100% customer misuse flagged, tech 0
    cust = engine.arbitrate_liability_split(
        estimated_revisit_cost_inr=Decimal('800.00'),
        fault_party='TECHNICIAN_WORKMANSHIP',
        days_since_repair=2,
        customer_tamper_evidence=True,
    )
    assert cust['effective_fault_party'] == 'CUSTOMER_MISUSE'
    assert cust['tech_chargeback_inr'] == Decimal('0.00')
    assert cust['customer_misuse_pct'] == Decimal('100.00')


def test_reserve_adequacy_calculator():
    solvent = engine.calculate_reserve_adequacy(
        current_balance_inr=Decimal('30000.00'),
        committed_liability_inr=Decimal('2000.00'),
        minimum_solvency_floor_inr=Decimal('15000.00'),
        avg_monthly_burn_inr=Decimal('7000.00'),
        open_claims_count=4,
    )
    assert solvent['solvency_status'] == 'SOLVENT'
    assert solvent['net_free_balance_inr'] == 28000.0
    assert solvent['recommended_top_up_inr'] == 0.0

    watch = engine.calculate_reserve_adequacy(
        current_balance_inr=Decimal('16000.00'),
        committed_liability_inr=Decimal('1000.00'),
        minimum_solvency_floor_inr=Decimal('15000.00'),
        open_claims_count=2,
    )
    assert watch['solvency_status'] == 'WATCH'
    assert watch['recommended_top_up_inr'] == 3750.0

    under = engine.calculate_reserve_adequacy(
        current_balance_inr=Decimal('9000.00'),
        committed_liability_inr=Decimal('1000.00'),
        minimum_solvency_floor_inr=Decimal('15000.00'),
    )
    assert under['solvency_status'] == 'UNDERFUNDED'
    assert under['recommended_top_up_inr'] == 10750.0
