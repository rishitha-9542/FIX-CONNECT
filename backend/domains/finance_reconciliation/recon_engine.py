"""
FIXCONNECT - Finance Reconciliation Calculation Engine
Decimal GST credit/debit adjustments, bank fee tolerance matching, and GSTR-3B ITC netting.
"""

import csv
import io
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable

TWO = Decimal('0.01')
ZERO = Decimal('0.00')
HUNDRED = Decimal('100.00')
TOLERANCE_THRESHOLD_INR = Decimal('5.00')


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO, rounding=ROUND_HALF_UP)


def compute_gst_note_amounts(taxable_amount: Decimal, gst_rate_pct=Decimal('18.00'), is_intrastate: bool = True) -> dict:
    rate = Decimal(str(gst_rate_pct))
    gst_tot = _q(taxable_amount * rate / HUNDRED)
    if is_intrastate:
        cgst = _q(gst_tot / Decimal('2'))
        sgst = _q(gst_tot - cgst)
        igst = ZERO
    else:
        cgst = ZERO
        sgst = ZERO
        igst = gst_tot
    return {
        'taxable_adjustment': taxable_amount,
        'cgst_adjustment': cgst,
        'sgst_adjustment': sgst,
        'igst_adjustment': igst,
        'total_note_amount': _q(taxable_amount + gst_tot),
    }


def classify_bank_statement_match(bank_amount: Decimal, ledger_amount: Decimal) -> tuple[Decimal, str]:
    variance = _q(bank_amount - ledger_amount)
    abs_var = abs(variance)
    if abs_var == ZERO:
        return variance, 'AUTO_MATCHED'
    if abs_var <= TOLERANCE_THRESHOLD_INR:
        return variance, 'TOLERANCE_MATCHED'
    return variance, 'UNMATCHED'


def compute_gstr3b_net_summary(
    gross_output_gst: Decimal,
    notes: Iterable,
    eligible_purchase_itc: Decimal,
) -> dict:
    """
    Computes net GSTR-3B tax liability:
      Output Liability = gross_output_gst - active Credit Notes + active Debit Notes
      Net Cash Payable = max(0, Output Liability - eligible Purchase ITC)
    """
    credit_gst = ZERO
    debit_gst = ZERO
    for n in notes:
        if n.status not in ('ISSUED', 'APPLIED'):
            continue
        gst_part = _q(Decimal(str(n.cgst_adjustment or 0)) + Decimal(str(n.sgst_adjustment or 0)) + Decimal(str(n.igst_adjustment or 0)))
        if n.note_type == 'CREDIT_NOTE':
            credit_gst = _q(credit_gst + gst_part)
        else:
            debit_gst = _q(debit_gst + gst_part)

    net_output_liability = max(ZERO, _q(Decimal(str(gross_output_gst)) - credit_gst + debit_gst))
    itc_applied = min(net_output_liability, Decimal(str(eligible_purchase_itc)))
    net_cash_payable = _q(net_output_liability - itc_applied)
    itc_carryforward = max(ZERO, _q(Decimal(str(eligible_purchase_itc)) - itc_applied))
    return {
        'gross_output_gst': float(_q(Decimal(str(gross_output_gst)))),
        'credit_notes_gst_reduction': float(credit_gst),
        'debit_notes_gst_addition': float(debit_gst),
        'net_output_gst_liability': float(net_output_liability),
        'eligible_input_tax_credit': float(_q(Decimal(str(eligible_purchase_itc)))),
        'itc_utilized': float(_q(itc_applied)),
        'net_cash_gst_payable': float(net_cash_payable),
        'itc_balance_carryforward': float(itc_carryforward),
    }


def export_reconciliation_csv(matches: Iterable) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow(['statement_ref', 'bank_account', 'txn_date', 'bank_amount', 'ledger_ref', 'ledger_amount', 'variance', 'match_status'])
    for m in matches:
        ref = str(m.statement_ref or '')
        if ref and ref[0] in ('=', '+', '-', '@'):
            ref = "'" + ref
        writer.writerow([
            ref, m.bank_account_code, m.txn_date.isoformat() if m.txn_date else '',
            f"{Decimal(str(m.bank_amount)):.2f}", m.ledger_reference_id,
            f"{Decimal(str(m.ledger_amount)):.2f}", f"{Decimal(str(m.variance_amount)):.2f}",
            m.match_status,
        ])
    return buf.getvalue()
