"""
Unit tests for ISO 2859-1 AQL Dock Sampling, Lot Verdict & Shortage Variance Engine.
"""

from decimal import Decimal
import pytest

from backend.domains.grn_warehouse.receiving_engine import (
    compute_aql_sample_size,
    compute_variance_amount,
    evaluate_dock_qc_lot,
)
from backend.domains.grn_warehouse.validators import GRNWarehouseError, validate_bin_payload, validate_grn_payload


def test_aql_sample_sizing_and_lot_verdicts():
    assert compute_aql_sample_size(20) == 5
    assert compute_aql_sample_size(80) == 13
    assert compute_aql_sample_size(200) == 32
    assert compute_aql_sample_size(500) == 50

    pass_lot = evaluate_dock_qc_lot(received_qty=100, sample_size=40, defects_found=1, aql_threshold_pct=2.5)
    assert pass_lot["lot_verdict"] == "PASS_ACCEPT_ALL"
    assert pass_lot["accepted_qty"] == 100
    assert pass_lot["rejected_qty"] == 0

    cond_lot = evaluate_dock_qc_lot(received_qty=100, sample_size=40, defects_found=2, aql_threshold_pct=2.5)
    assert cond_lot["lot_verdict"] == "CONDITIONAL_SORT"
    assert cond_lot["rejected_qty"] == 5
    assert cond_lot["accepted_qty"] == 95

    fail_lot = evaluate_dock_qc_lot(received_qty=100, sample_size=20, defects_found=5, aql_threshold_pct=2.5)
    assert fail_lot["lot_verdict"] == "FAIL_REJECT_LOT"
    assert fail_lot["accepted_qty"] == 0
    assert fail_lot["rejected_qty"] == 100

    assert compute_variance_amount(4, Decimal("1250.00")) == Decimal("5000.00")


def test_grn_and_bin_validators():
    with pytest.raises(GRNWarehouseError):
        validate_bin_payload({"bin_code": "B1", "zone_type": "UNKNOWN_ZONE", "aisle": "A", "rack_level": "1"})
    with pytest.raises(GRNWarehouseError):
        validate_grn_payload(
            {
                "po_reference": "PO-10",
                "vendor_name": "Vendor",
                "invoice_number": "INV-1",
                "sku": "SKU-1",
                "part_description": "Part",
                "expected_qty": 10,
                "received_qty": -1,
                "unit_cost": 100,
            }
        )
