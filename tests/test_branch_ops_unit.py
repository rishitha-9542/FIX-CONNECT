"""
Unit tests for Branch Ops validators (GSTIN checksum, PIN, geo bounds, status matrices),
Decimal royalty/TDS computation, CSV formula neutralization, and Haversine geometry.
"""

from decimal import Decimal
import types

import pytest

from backend.domains.branch_ops.capacity_scheduler import haversine_distance_km
from backend.domains.branch_ops.royalty_engine import (
    calculate_royalty_breakdown,
    export_royalties_csv,
    period_to_calendar_quarter,
)
from backend.domains.branch_ops.validators import (
    BranchStateError,
    BranchValidationError,
    compute_gstin_check_char,
    normalize_state_code,
    validate_branch_status_transition,
    validate_geo_coordinates,
    validate_gstin,
    validate_pincode,
    validate_settlement_status_transition,
)


def _valid_gstin(prefix14: str = "37AABCU9603R1Z") -> str:
    return prefix14 + compute_gstin_check_char(prefix14)


def test_gstin_checksum_state_and_pincode_validation():
    gstin = _valid_gstin("37AABCU9603R1Z")
    assert validate_gstin(gstin, state_code="AP") == gstin
    assert normalize_state_code("AP") == "37"
    assert validate_pincode("520010") == "520010"

    bad_check = gstin[:-1] + ("0" if gstin[-1] != "0" else "1")
    with pytest.raises(BranchValidationError):
        validate_gstin(bad_check, state_code="37")

    with pytest.raises(BranchValidationError):
        validate_gstin(gstin, state_code="KA")

    with pytest.raises(BranchValidationError):
        validate_pincode("012345")


def test_geo_bounds_and_state_transition_matrices():
    lat, lon = validate_geo_coordinates("16.5062", "80.6480")
    assert lat == Decimal("16.5062000")
    assert lon == Decimal("80.6480000")

    with pytest.raises(BranchValidationError):
        validate_geo_coordinates(51.5074, -0.1278)  # Outside India operational box

    assert validate_branch_status_transition("ONBOARDING", "ACTIVE") == "ACTIVE"
    with pytest.raises(BranchStateError):
        validate_branch_status_transition("CLOSED", "ACTIVE")

    assert validate_settlement_status_transition("DRAFT", "APPROVED") == "APPROVED"
    with pytest.raises(BranchStateError):
        validate_settlement_status_transition("SETTLED", "DRAFT")


def test_royalty_decimal_breakdown_with_volume_tier_and_csv_sanitization():
    # gross=700000, parts=100000 -> commissionable=600000 (500k @ 12% + 100k @ 10% = 70000)
    # marketing 2% of 600k = 12000; fees=82000; gst 18% = 14760; tds 5% of 600k = 30000
    # net = 700000 - (82000 + 14760 + 30000) = 573240.00
    res = calculate_royalty_breakdown(
        gross_revenue="700000.00",
        parts_passthrough="100000.00",
        royalty_rate_pct=12,
        marketing_fund_pct=2,
        tds_rate_pct=5,
        apply_volume_tiers=True,
    )
    assert res["commissionable_revenue"] == Decimal("600000.00")
    assert res["volume_tier_applied"] is True
    assert res["royalty_fee"] == Decimal("70000.00")
    assert res["marketing_fee"] == Decimal("12000.00")
    assert res["gst_on_fees"] == Decimal("14760.00")
    assert res["tds_withheld"] == Decimal("30000.00")
    assert res["net_franchise_remittance"] == Decimal("573240.00")

    assert period_to_calendar_quarter("2026-11") == "2026-Q4"

    fake_row = types.SimpleNamespace(
        settlement_code="=MALICIOUS",
        branch=types.SimpleNamespace(branch_code="VJA01", name="Hub"),
        period_month="2026-12",
        status="SETTLED",
        gross_revenue=Decimal("10000.00"),
        parts_passthrough=Decimal("0.00"),
        commissionable_revenue=Decimal("10000.00"),
        royalty_fee=Decimal("1200.00"),
        marketing_fee=Decimal("200.00"),
        gst_on_fees=Decimal("252.00"),
        tds_withheld=Decimal("500.00"),
        net_franchise_remittance=Decimal("7848.00"),
        utr_reference="UTR123456",
        settled_at=None,
    )
    csv_text = export_royalties_csv([fake_row])
    assert "'=MALICIOUS" in csv_text


def test_haversine_distance_sanity():
    # Vijayawada (16.5062, 80.6480) to Guntur (16.3067, 80.4365) ~ 31-32 km
    dist = haversine_distance_km(16.5062, 80.6480, 16.3067, 80.4365)
    assert 25.0 < dist < 40.0
