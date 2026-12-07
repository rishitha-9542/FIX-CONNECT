"""
Unit tests for Spare Returns grading engine & validators (Domain 48).
"""

import pytest
from backend.domains.spare_returns.returns_engine import compute_credit_memo_amounts
from backend.domains.spare_returns.validators import SpareReturnsError, validate_rma_payload


def test_restocking_fee_and_doa_waiver():
    open_box = compute_credit_memo_amounts(
        qty_returned=2,
        unit_cost_inr=500.0,
        condition_grade='B_OPEN_BOX',
        return_reason='UNUSED_JOB_CANCELLED',
    )
    assert open_box['restocking_fee_inr'] == 100.0
    assert open_box['net_credit_inr'] == 900.0

    doa = compute_credit_memo_amounts(
        qty_returned=1,
        unit_cost_inr=1200.0,
        condition_grade='DAMAGED',
        return_reason='DEFECTIVE_DOA',
    )
    assert doa['restocking_fee_inr'] == 0.0
    assert doa['net_credit_inr'] == 1200.0


def test_rma_validator_rejects_bad_reason():
    with pytest.raises(SpareReturnsError):
        validate_rma_payload({'technician_id': 4, 'sku_code': 'CAP-10', 'qty_returned': 1, 'original_unit_cost_inr': 200, 'return_reason': 'LOST'})
