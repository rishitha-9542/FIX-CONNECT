"""
Unit tests for Appliance Passport health scoring (with water TDS hardness penalty),
BER (Beyond Economical Repair) ratio & trade-in valuation, and validators.
"""

from datetime import date, timedelta
from decimal import Decimal
import types

import pytest

from backend.domains.appliance_passport.lifecycle_engine import (
    compute_appliance_health_score,
    evaluate_ber_and_trade_in,
)
from backend.domains.appliance_passport.validators import (
    PassportValidationError,
    parse_purchase_date,
    validate_serial,
)


def test_health_score_penalizes_age_overdue_service_and_high_water_tds():
    today = date(2026, 12, 1)
    fresh = compute_appliance_health_score("WASHING_MACHINE", today - timedelta(days=30), water_tds_ppm=180, as_of=today)
    hard_water_old = compute_appliance_health_score(
        "WASHING_MACHINE",
        today - timedelta(days=1825),  # 5 yrs
        last_serviced_on=today - timedelta(days=365),
        service_count=6,
        water_tds_ppm=800,
        as_of=today,
    )
    assert fresh >= 90
    assert hard_water_old < 55


def test_ber_engine_triggers_replacement_above_50pct_depreciated_value():
    today = date(2026, 12, 1)
    appliance = types.SimpleNamespace(
        passport_code="PASS-TEST01",
        serial_number="DKN1234567",
        device_category="AIR_CONDITIONER",
        purchase_date=today - timedelta(days=2555),  # ~7 years old
        purchase_price=Decimal("40000.00"),
        cumulative_repair_spend=Decimal("6000.00"),
        health_score=48,
    )
    res = evaluate_ber_and_trade_in(appliance, proposed_repair_cost=Decimal("7000.00"), as_of=today)
    assert res["ber_triggered"] is True
    assert res["recommendation"] == "REPLACE_AND_TRADE_IN"
    assert res["ewaste_recycling_bonus"] == Decimal("1500.00")
    assert res["total_credit"] > Decimal("1500.00")
    assert len(res["certificate_hash"]) == 64


def test_passport_validators_reject_future_dates_and_bad_serials():
    with pytest.raises(PassportValidationError):
        parse_purchase_date((date.today() + timedelta(days=2)).isoformat())

    with pytest.raises(PassportValidationError):
        validate_serial("00000")
