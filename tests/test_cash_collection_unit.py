"""
Unit tests for COD Cash Collection engine & validators (Domain 44).
"""

import pytest
from backend.domains.cash_collection.cod_engine import evaluate_deposit_reconciliation
from backend.domains.cash_collection.validators import CashCollectionError, validate_collection_payload


def test_deposit_reconciliation_verified_vs_shortfall():
    exact = evaluate_deposit_reconciliation(2500.0, 2500.0)
    assert exact['verified_status'] == 'VERIFIED'
    assert exact['shortfall_inr'] == 0.0

    short = evaluate_deposit_reconciliation(2500.0, 2200.0)
    assert short['verified_status'] == 'DISCREPANCY'
    assert short['shortfall_inr'] == 300.0


def test_collection_validator_rejects_negative_amount():
    with pytest.raises(CashCollectionError):
        validate_collection_payload({'booking_id': 1, 'technician_id': 4, 'amount_inr': -50})
