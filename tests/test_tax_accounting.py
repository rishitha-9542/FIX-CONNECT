"""
FIXCONNECT - Tax Accounting & Double-Entry Ledger Tests (tests/test_tax_accounting.py)
Validates Indian GST rules (SAC 998717), TDS Section 194C, balanced journal entries, and GSTR-1 summaries.
"""

import pytest
from backend.services.tax_accounting_service import TaxAccountingService, AccountType


def test_deferred_inspection_only_tax_breakdown():
    # Customer pays only ₹199 inspection fee
    inv = TaxAccountingService.calculate_invoice_breakdown(
        labor_amount=0.0,
        parts_amount=0.0,
        is_deferred_inspection_only=True,
        inspection_fee=199.00,
        customer_state_code="37"
    )

    assert inv["booking_fee"] == 0.00
    assert inv["grand_total"] == 199.00
    assert inv["is_deferred"] is True
    assert inv["is_intra_state"] is True
    assert inv["cgst_rate"] == 9.0
    assert inv["sgst_rate"] == 9.0
    assert inv["total_gst"] > 0
    # Technician gets 100% of inspection fee (less 1% TDS)
    assert inv["technician_gross"] == 199.00
    assert inv["technician_tds_194c"] == 1.99
    assert inv["technician_net_payable"] == 197.01
    assert inv["platform_net_commission"] == 0.00


def test_full_repair_with_100_percent_inspection_fee_credit():
    # Labor: ₹600, Parts: ₹800 = Gross ₹1400.
    # Less ₹199 inspection fee credit = Net ₹1201.
    inv = TaxAccountingService.calculate_invoice_breakdown(
        labor_amount=600.0,
        parts_amount=800.0,
        is_deferred_inspection_only=False,
        inspection_fee=199.00,
        customer_state_code="37"
    )

    assert inv["booking_fee"] == 0.00
    assert inv["is_deferred"] is False
    assert inv["gross_repair_total"] == 1400.00
    assert inv["inspection_fee_credit_applied"] == 199.00
    assert inv["net_customer_payable"] == 1201.00
    assert inv["platform_commission_gross"] == 90.00  # 15% on 600 labor


def test_double_entry_journal_balancing():
    inv = TaxAccountingService.calculate_invoice_breakdown(
        labor_amount=500.0,
        parts_amount=700.0,
        is_deferred_inspection_only=False
    )

    tx = TaxAccountingService.record_booking_completion_journal("BK-TEST-JRN-01", inv)
    assert tx.is_balanced is True

    # Total Debits must strictly equal Total Credits
    total_dr = sum(l.debit for l in tx.lines)
    total_cr = sum(l.credit for l in tx.lines)
    assert round(total_dr, 2) == round(total_cr, 2)


def test_trial_balance_and_gstr1_summary():
    tb = TaxAccountingService.get_trial_balance()
    assert tb["is_balanced"] is True
    assert len(tb["accounts"]) >= 8

    gstr1 = TaxAccountingService.generate_gstr1_summary(month=9, year=2026)
    assert gstr1["gstin"] == "37AAACF1234F1Z5"
    assert gstr1["return_period"] == "09-2026"
    assert "b2c_small_supplies" in gstr1
