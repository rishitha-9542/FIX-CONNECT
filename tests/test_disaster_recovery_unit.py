"""
Unit tests for Domain 35 SRE SLO error-budget burn rate and circuit breaker state machine.
"""

import pytest

from backend.domains.disaster_recovery.slo_budget_engine import (
    advance_circuit_breaker,
    evaluate_error_budget,
)
from backend.domains.disaster_recovery.validators import DrValidationError, validate_backup_payload


def test_error_budget_burn_and_status():
    healthy = evaluate_error_budget(99.9, 10000, 2)
    assert healthy['status'] == 'HEALTHY'
    assert healthy['error_budget_remaining_pct'] > 70.0

    exhausted = evaluate_error_budget(99.9, 1000, 5)
    assert exhausted['status'] == 'BUDGET_EXHAUSTED'
    assert exhausted['burn_rate'] >= 1.0


def test_circuit_breaker_state_transitions():
    st, fails, tripped = advance_circuit_breaker('CLOSED', 2, 3, 'FAILURE')
    assert st == 'OPEN' and fails == 3 and tripped is True

    st2, _, _ = advance_circuit_breaker(st, fails, 3, 'PROBE')
    assert st2 == 'HALF_OPEN'

    st3, fails3, _ = advance_circuit_breaker(st2, fails, 3, 'SUCCESS')
    assert st3 == 'CLOSED' and fails3 == 0


def test_backup_payload_validation():
    with pytest.raises(DrValidationError):
        validate_backup_payload({'storage_target': 'local', 'sha256_checksum': 'bad', 'size_mb': 10, 'restore_duration_sec': 5})
