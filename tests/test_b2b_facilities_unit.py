"""
Unit tests for B2B Facilities validators, GST intra/inter-state invoice consolidation,
SLA breach penalty credit, credit-limit exposure, and AR aging CSV generation.
"""

from datetime import date, timedelta
from decimal import Decimal
import types

import pytest

from backend.domains.branch_ops.validators import compute_gstin_check_char
from backend.domains.b2b_facilities.billing_engine import (
    compute_sla_breach_credit,
    consolidate_work_orders_invoice,
    evaluate_credit_exposure,
    export_ar_aging_csv,
)
from backend.domains.b2b_facilities.validators import (
    B2BStateError,
    B2BValidationError,
    validate_gstin_pan,
    validate_work_order_transition,
)


def _gstin(prefix14: str) -> str:
    return prefix14 + compute_gstin_check_char(prefix14)


def test_gstin_and_embedded_pan_validation():
    gst = _gstin("37AABCU9603R1Z")
    valid_gst, valid_pan = validate_gstin_pan(gst, "AABCU9603R")
    assert valid_gst == gst
    assert valid_pan == "AABCU9603R"

    with pytest.raises(B2BValidationError):
        validate_gstin_pan(gst, "ZZZZZ9999Z")


def test_intra_vs_interstate_gst_consolidation_and_sla_credits():
    # Labor=10000 (breached -> 15% SLA credit = 1500.00), Parts=2000 => gross=12000, taxable=10500
    # GST 18% on 10500 = 1890 (CGST 945 + SGST 945), TDS 2% on 10500 = 210 -> net_payable = 12180.00
    credit = compute_sla_breach_credit("10000.00", True)
    assert credit == Decimal("1500.00")

    wos = [
        types.SimpleNamespace(labor_amount=Decimal("10000.00"), parts_amount=Decimal("2000.00"), sla_penalty_credit=credit),
    ]
    intra = consolidate_work_orders_invoice(_gstin("37AABCU9603R1Z"), wos)
    assert intra["is_intrastate"] is True
    assert intra["taxable_value"] == Decimal("10500.00")
    assert intra["cgst_amount"] == Decimal("945.00")
    assert intra["sgst_amount"] == Decimal("945.00")
    assert intra["igst_amount"] == Decimal("0.00")
    assert intra["tds_deductible_194c"] == Decimal("210.00")
    assert intra["net_payable"] == Decimal("12180.00")

    # Inter-state client (Karnataka '29') -> IGST 1890, CGST/SGST = 0
    inter = consolidate_work_orders_invoice(_gstin("29AABCU9603R1Z"), wos)
    assert inter["is_intrastate"] is False
    assert inter["cgst_amount"] == Decimal("0.00")
    assert inter["igst_amount"] == Decimal("1890.00")


def test_credit_exposure_ar_csv_and_wo_transitions():
    acc = types.SimpleNamespace(credit_limit=Decimal("50000.00"))
    invs = [
        types.SimpleNamespace(
            invoice_number="=B2B-1",
            account_id=1,
            billing_period="2026-11",
            status="ISSUED",
            taxable_value=Decimal("35000.00"),
            cgst_amount=Decimal("3150.00"),
            sgst_amount=Decimal("3150.00"),
            igst_amount=Decimal("0.00"),
            net_payable=Decimal("41300.00"),
            paid_amount=Decimal("0.00"),
            due_date=date(2026, 10, 15),
        )
    ]
    exp = evaluate_credit_exposure(acc, invs, new_amount=Decimal("12000.00"))
    assert exp["exceeds_limit"] is True
    assert exp["current_outstanding"] == 41300.0

    csv_text = export_ar_aging_csv(invs, as_of_date=date(2026, 12, 1))
    assert "'=B2B-1" in csv_text
    assert "31-60_DAYS" in csv_text

    assert validate_work_order_transition("OPEN", "ASSIGNED") == "ASSIGNED"
    with pytest.raises(B2BStateError):
        validate_work_order_transition("INVOICED", "CANCELLED")
