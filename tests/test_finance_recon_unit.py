"""
Unit tests for Finance Reconciliation Decimal GST notes, bank statement matching,
GSTR-3B ITC netting, CSV formula protection, and state transition rules.
"""

from decimal import Decimal
import types

import pytest

from backend.domains.finance_reconciliation.recon_engine import (
    classify_bank_statement_match,
    compute_gst_note_amounts,
    compute_gstr3b_net_summary,
    export_reconciliation_csv,
)
from backend.domains.finance_reconciliation.validators import (
    FinanceStateError,
    validate_batch_transition,
    validate_cb_transition,
)


def test_gst_credit_note_intra_and_interstate_and_gstr3b_netting():
    intra = compute_gst_note_amounts(Decimal("1000.00"), gst_rate_pct=Decimal("18.00"), is_intrastate=True)
    assert intra["cgst_adjustment"] == Decimal("90.00")
    assert intra["sgst_adjustment"] == Decimal("90.00")
    assert intra["igst_adjustment"] == Decimal("0.00")
    assert intra["total_note_amount"] == Decimal("1180.00")

    notes = [
        types.SimpleNamespace(
            note_type="CREDIT_NOTE", status="ISSUED",
            cgst_adjustment=Decimal("90.00"), sgst_adjustment=Decimal("90.00"), igst_adjustment=Decimal("0.00")
        ),
        types.SimpleNamespace(
            note_type="DEBIT_NOTE", status="ISSUED",
            cgst_adjustment=Decimal("0.00"), sgst_adjustment=Decimal("0.00"), igst_adjustment=Decimal("36.00")
        ),
    ]
    # Output = 1000 - 180 + 36 = 856; ITC = 500 -> Net Cash = 356.00
    gstr3b = compute_gstr3b_net_summary(Decimal("1000.00"), notes, Decimal("500.00"))
    assert gstr3b["net_output_gst_liability"] == 856.0
    assert gstr3b["net_cash_gst_payable"] == 356.0


def test_bank_statement_tolerance_classification_and_csv_sanitization():
    assert classify_bank_statement_match(Decimal("500.00"), Decimal("500.00")) == (Decimal("0.00"), "AUTO_MATCHED")
    assert classify_bank_statement_match(Decimal("497.50"), Decimal("500.00")) == (Decimal("-2.50"), "TOLERANCE_MATCHED")
    assert classify_bank_statement_match(Decimal("420.00"), Decimal("500.00")) == (Decimal("-80.00"), "UNMATCHED")

    csv_out = export_reconciliation_csv([
        types.SimpleNamespace(
            statement_ref="=STMT1", bank_account_code="HDFC-01", txn_date=None,
            bank_amount=Decimal("100.00"), ledger_reference_id="BK-1",
            ledger_amount=Decimal("100.00"), variance_amount=Decimal("0.00"), match_status="AUTO_MATCHED"
        )
    ])
    assert "'=STMT1" in csv_out


def test_refund_batch_and_chargeback_state_transitions():
    assert validate_batch_transition("PREPARED", "APPROVED") == "APPROVED"
    with pytest.raises(FinanceStateError):
        validate_batch_transition("PREPARED", "DISBURSED")

    assert validate_cb_transition("OPEN", "EVIDENCE_SUBMITTED") == "EVIDENCE_SUBMITTED"
    with pytest.raises(FinanceStateError):
        validate_cb_transition("WON", "LOST")
