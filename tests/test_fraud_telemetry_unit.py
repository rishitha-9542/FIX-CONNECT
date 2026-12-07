"""
Unit tests for Fraud Telemetry risk scoring & validators (Domain 41).
"""

import pytest
from backend.domains.fraud_telemetry.risk_engine import compute_composite_risk_score
from backend.domains.fraud_telemetry.validators import FraudTelemetryError, validate_velocity_rule


def test_composite_risk_scoring_tiers():
    low = compute_composite_risk_score(
        events_in_window=1,
        max_events_per_hour=5,
        rule_weight=30.0,
    )
    assert low['decision'] == 'ALLOW'
    assert low['velocity_breached'] is False

    crit = compute_composite_risk_score(
        events_in_window=12,
        max_events_per_hour=3,
        rule_weight=35.0,
        device_blocked=True,
        prior_confirmed_flags=1,
    )
    assert crit['risk_tier'] == 'CRITICAL'
    assert crit['decision'] == 'AUTO_HOLD'


def test_velocity_validator_bounds():
    with pytest.raises(FraudTelemetryError):
        validate_velocity_rule({'entity_scope': 'INVALID', 'metric_name': 'x'})
