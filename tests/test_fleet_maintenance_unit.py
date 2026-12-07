"""
Unit tests for Fleet Maintenance compliance & EV tariff engine (Domain 46).
"""

import pytest
from backend.domains.fleet_maintenance.fleet_engine import (
    compute_ev_reimbursement,
    evaluate_vehicle_compliance,
)
from backend.domains.fleet_maintenance.validators import FleetError, validate_vehicle_payload


def test_compliance_grounding_and_ev_tariff():
    st, breaches = evaluate_vehicle_compliance('2026-12-01', '2027-01-01', '2026-12-07')
    assert st == 'GROUNDED'
    assert 'INSURANCE_EXPIRED' in breaches

    ok_st, ok_br = evaluate_vehicle_compliance('2027-06-01', '2027-06-01', '2026-12-07')
    assert ok_st == 'COMPLIANT' and ok_br == []
    assert compute_ev_reimbursement(10.0) == 85.0


def test_vehicle_validator_rejects_negative_odometer():
    with pytest.raises(FleetError):
        validate_vehicle_payload({'vehicle_reg': 'KA05EV1', 'technician_id': 4, 'odometer_km': -5, 'insurance_expiry': '2027-01-01'})
