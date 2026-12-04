"""
Unit tests for Insurance Underwriting, Depreciation, Fraud Scoring & OEM RMA Engine.
"""

from datetime import date, timedelta
from decimal import Decimal
import pytest

from backend.domains.insurance_rma.adjudication_engine import (
    can_transition_claim,
    can_transition_rma,
    compute_depreciation_rate,
    compute_policy_quote,
    score_claim_and_payout,
)
from backend.domains.insurance_rma.validators import (
    InsuranceRMAError,
    validate_policy_payload,
    validate_rma_payload,
)


def test_policy_underwriting_quote_multi_year_and_age_load():
    today = date.today()
    quote = compute_policy_quote(
        appliance_category="AC",
        invoice_value=Decimal("40000.00"),
        purchase_date=today - timedelta(days=500),
        start_date=today,
        coverage_tier="COMPREHENSIVE_ADP",
        term_years=2,
    )
    # 40000 * 0.075 * 1.15 * 1.12 = 3864.00 annual
    assert quote["annual_premium"] == Decimal("3864.00")
    assert quote["total_premium"] == Decimal("7109.76")
    assert quote["coverage_limit"] == Decimal("36000.00")
    assert quote["deductible_pct"] == Decimal("5.00")
    assert quote["waiting_period_days"] == 15
    assert quote["covers_adp"] is True


def test_zero_dep_vs_standard_depreciation_and_fraud_risk_scoring():
    today = date.today()
    purchase_2yr = today - timedelta(days=550)
    assert compute_depreciation_rate(purchase_2yr, today, "ZERO_DEP_VIP") == Decimal("0.00")
    assert compute_depreciation_rate(purchase_2yr, today, "STANDARD_EXTENDED") == Decimal("0.20")

    high_risk = score_claim_and_payout(
        policy_start_date=today - timedelta(days=18),
        purchase_date=purchase_2yr,
        waiting_period_days=15,
        coverage_tier="COMPREHENSIVE_ADP",
        deductible_pct=Decimal("5.00"),
        remaining_coverage=Decimal("20000.00"),
        incident_date=today,
        claimed_amount=Decimal("16000.00"),
        prior_claims_count=2,
        prior_rejected_count=1,
    )
    assert high_risk["fraud_risk_score"] >= 80.0
    assert high_risk["initial_status"] == "SURVEY_REQUIRED"
    assert high_risk["depreciation_deducted"] == Decimal("3200.00")
    assert high_risk["deductible_amount"] == Decimal("640.00")
    assert high_risk["approved_payout"] == Decimal("12160.00")


def test_state_machines_and_payload_validation():
    assert can_transition_claim("UNDER_REVIEW", "APPROVED")[0] is True
    assert can_transition_claim("SETTLED", "REJECTED")[0] is False
    assert can_transition_rma("INITIATED", "IN_TRANSIT_TO_OEM")[0] is True
    assert can_transition_rma("APPROVED_CREDIT", "INITIATED")[0] is False

    with pytest.raises(InsuranceRMAError):
        validate_policy_payload(
            {
                "appliance_category": "AC",
                "brand_name": "LG",
                "model_number": "X1",
                "serial_number": "SN9999",
                "invoice_value": "40000",
                "purchase_date": (date.today() + timedelta(days=5)).isoformat(),
                "start_date": date.today().isoformat(),
            }
        )

    with pytest.raises(InsuranceRMAError):
        validate_rma_payload(
            {
                "oem_vendor_name": "LG",
                "spare_part_sku": "SKU-1",
                "part_description": "Motor",
                "serial_or_batch_code": "B1",
                "fault_code": "INVALID_CODE",
                "unit_cost": "100",
            }
        )
