"""
Unit tests for Supplier Scorecards quantitative scoring engine, auto-downgrade rules & validators.
"""

from datetime import date
from decimal import Decimal
import pytest

from backend.domains.supplier_scorecards.scoring_engine import (
    compute_composite_score,
    compute_defect_ppm,
    compute_otd_pct,
    compute_ppm_inverse_score,
    determine_rating_grade,
    determine_tier_transition,
    evaluate_delivery_metric,
)
from backend.domains.supplier_scorecards.validators import (
    SupplierScorecardError,
    validate_blacklist_payload,
    validate_delivery_metric_payload,
    validate_supplier_payload,
)


def test_otd_ppm_and_composite_score_math():
    assert compute_otd_pct(38, 40) == Decimal("95.00")
    assert compute_defect_ppm(5, 1000) == Decimal("5000.00")
    assert compute_ppm_inverse_score(Decimal("0.00")) == Decimal("100.00")
    assert compute_ppm_inverse_score(Decimal("5000.00")) == Decimal("80.00")
    assert compute_ppm_inverse_score(Decimal("25000.00")) == Decimal("0.00")
    assert compute_ppm_inverse_score(Decimal("40000.00")) == Decimal("0.00")

    # 95% OTD (38.00) + 5000 PPM->80 (28.00) + 100% Inv (15.00) + KYC True (10.00) = 91.00 -> A_PLUS
    verified_score = compute_composite_score(
        Decimal("95.00"),
        Decimal("5000.00"),
        Decimal("100.00"),
        kyc_verified=True,
    )
    assert verified_score == Decimal("91.00")
    assert determine_rating_grade(verified_score) == "A_PLUS"

    unverified_score = compute_composite_score(
        Decimal("95.00"),
        Decimal("5000.00"),
        Decimal("100.00"),
        kyc_verified=False,
    )
    assert unverified_score == Decimal("81.00")
    assert determine_rating_grade(unverified_score) == "A"

    evaluated = evaluate_delivery_metric(
        total_orders=50,
        on_time_orders=35,
        units_supplied=1000,
        defective_units=10,
        invoice_accuracy_pct=Decimal("80.00"),
        kyc_verified=False,
    )
    # OTD=70 (28.0) + PPM=10000->60 (21.0) + Inv=80 (12.0) + KYC=0 = 61.00 -> Grade C
    assert evaluated["otd_pct"] == Decimal("70.00")
    assert evaluated["defect_ppm"] == Decimal("10000.00")
    assert evaluated["composite_score"] == Decimal("61.00")
    assert evaluated["rating_grade"] == "C"


def test_auto_downgrade_to_probation_and_blacklist_rules():
    # Grade C downgrades PREFERRED -> PROBATION
    c_transition = determine_tier_transition(
        "PREFERRED",
        [
            {
                "period_month": "2026-10",
                "composite_score": Decimal("61.00"),
                "defect_ppm": Decimal("10000.00"),
                "rating_grade": "C",
            }
        ],
    )
    assert c_transition["downgraded"] is True
    assert c_transition["new_tier"] == "PROBATION"

    # Single period with PPM > 25000 downgrades to PROBATION, not BLACKLISTED yet
    single_critical = determine_tier_transition(
        "APPROVED",
        [
            {
                "period_month": "2026-10",
                "composite_score": Decimal("63.00"),
                "defect_ppm": Decimal("28000.00"),
                "rating_grade": "C",
            }
        ],
    )
    assert single_critical["downgraded"] is True
    assert single_critical["new_tier"] == "PROBATION"

    # Non-consecutive critical periods (good month in between) -> stays PROBATION, not BLACKLISTED
    non_consecutive = determine_tier_transition(
        "PROBATION",
        [
            {
                "period_month": "2026-09",
                "composite_score": Decimal("45.00"),
                "defect_ppm": Decimal("12000.00"),
                "rating_grade": "FAIL",
            },
            {
                "period_month": "2026-10",
                "composite_score": Decimal("88.00"),
                "defect_ppm": Decimal("1000.00"),
                "rating_grade": "A",
            },
            {
                "period_month": "2026-11",
                "composite_score": Decimal("48.00"),
                "defect_ppm": Decimal("26000.00"),
                "rating_grade": "FAIL",
            },
        ],
    )
    assert non_consecutive["new_tier"] == "PROBATION"

    # 2 consecutive critical periods (PPM > 25000 then score < 50) -> BLACKLISTED
    two_consecutive = determine_tier_transition(
        "PROBATION",
        [
            {
                "period_month": "2026-10",
                "composite_score": Decimal("55.00"),
                "defect_ppm": Decimal("26000.00"),
                "rating_grade": "C",
            },
            {
                "period_month": "2026-11",
                "composite_score": Decimal("42.00"),
                "defect_ppm": Decimal("18000.00"),
                "rating_grade": "FAIL",
            },
        ],
    )
    assert two_consecutive["downgraded"] is True
    assert two_consecutive["new_tier"] == "BLACKLISTED"


def test_validators_reject_invalid_gstin_pan_period_and_counts():
    with pytest.raises(SupplierScorecardError):
        validate_supplier_payload(
            {
                "legal_name": "Bad GSTIN Vendor",
                "gstin": "INVALIDGSTIN123",
            }
        )

    with pytest.raises(SupplierScorecardError):
        validate_supplier_payload(
            {
                "legal_name": "Bad PAN Vendor",
                "gstin": "37AABCU9603R1ZM",
                "pan_number": "12345ABCDE",
            }
        )

    with pytest.raises(SupplierScorecardError):
        validate_delivery_metric_payload(
            {
                "period_month": "2026-13",
                "total_orders": 10,
                "on_time_orders": 10,
                "units_supplied": 100,
                "defective_units": 0,
            }
        )

    with pytest.raises(SupplierScorecardError):
        validate_delivery_metric_payload(
            {
                "period_month": "2026-11",
                "total_orders": 10,
                "on_time_orders": 11,
                "units_supplied": 100,
                "defective_units": 0,
            }
        )

    with pytest.raises(SupplierScorecardError):
        validate_delivery_metric_payload(
            {
                "period_month": "2026-11",
                "total_orders": 10,
                "on_time_orders": 8,
                "units_supplied": 100,
                "defective_units": 101,
            }
        )

    with pytest.raises(SupplierScorecardError):
        validate_blacklist_payload({"reason": "bad"})
