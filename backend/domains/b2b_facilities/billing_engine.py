"""
FIXCONNECT - B2B Commercial GST Consolidation & SLA Credit Billing Engine
Calculates intra-state CGST/SGST vs inter-state IGST, SLA breach penalty credits,
Section 194C TDS withholding advisories, credit-limit exposure, and CSV AR aging.
"""

import csv
from datetime import date
import io
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable

from backend.domains.b2b_facilities.validators import parse_money

TWO = Decimal('0.01')
ZERO = Decimal('0.00')
HUNDRED = Decimal('100.00')
GST_RATE_PCT = Decimal('18.00')
TDS_194C_CORPORATE_PCT = Decimal('2.00')
SLA_BREACH_LABOR_CREDIT_PCT = Decimal('15.00')
PROVIDER_HOME_STATE_CODE = '37'  # Andhra Pradesh primary FixConnect GST registration


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO, rounding=ROUND_HALF_UP)


def compute_sla_breach_credit(labor_amount, sla_breached: bool) -> Decimal:
    """Awards 15% SLA credit on labor charges when commercial SLA deadline is missed."""
    if not sla_breached:
        return ZERO
    labor = parse_money(labor_amount, 'labor_amount')
    return _q(labor * SLA_BREACH_LABOR_CREDIT_PCT / HUNDRED)


def consolidate_work_orders_invoice(
    account_gstin: str,
    work_orders: Iterable,
    provider_state_code: str = PROVIDER_HOME_STATE_CODE,
) -> dict:
    """
    Aggregates verified commercial work orders into GST-compliant consolidated totals.
    Uses intra-state CGST (9%) + SGST (9%) when client GSTIN state matches provider,
    otherwise applies 18% IGST.
    """
    wo_list = list(work_orders)
    gross = ZERO
    sla_credits = ZERO

    for wo in wo_list:
        labor = Decimal(str(wo.labor_amount or 0))
        parts = Decimal(str(wo.parts_amount or 0))
        credit = Decimal(str(wo.sla_penalty_credit or 0))
        gross = _q(gross + labor + parts)
        sla_credits = _q(sla_credits + credit)

    taxable = max(ZERO, _q(gross - sla_credits))
    gst_total = _q(taxable * GST_RATE_PCT / HUNDRED)

    client_state = (account_gstin or '')[:2]
    is_intrastate = client_state == provider_state_code
    if is_intrastate:
        cgst = _q(gst_total / Decimal('2'))
        sgst = _q(gst_total - cgst)
        igst = ZERO
    else:
        cgst = ZERO
        sgst = ZERO
        igst = gst_total

    tds_194c = _q(taxable * TDS_194C_CORPORATE_PCT / HUNDRED)
    net_payable = _q(taxable + gst_total - tds_194c)

    return {
        'work_order_count': len(wo_list),
        'is_intrastate': is_intrastate,
        'gross_subtotal': gross,
        'sla_credit_total': sla_credits,
        'taxable_value': taxable,
        'cgst_amount': cgst,
        'sgst_amount': sgst,
        'igst_amount': igst,
        'tds_deductible_194c': tds_194c,
        'net_payable': net_payable,
    }


def evaluate_credit_exposure(account, existing_invoices: Iterable, new_amount: Decimal = ZERO) -> dict:
    """Computes unpaid AR balance against corporate credit_limit."""
    outstanding = ZERO
    for inv in existing_invoices:
        if inv.status != 'PAID':
            bal = max(ZERO, Decimal(str(inv.net_payable or 0)) - Decimal(str(inv.paid_amount or 0)))
            outstanding = _q(outstanding + bal)

    limit = Decimal(str(account.credit_limit or 0))
    projected = _q(outstanding + Decimal(str(new_amount or 0)))
    exceeds = projected > limit
    utilization_pct = round(float((projected / limit) * HUNDRED), 2) if limit > ZERO else 0.0

    return {
        'credit_limit': float(limit),
        'current_outstanding': float(outstanding),
        'projected_exposure': float(projected),
        'exceeds_limit': exceeds,
        'utilization_pct': utilization_pct,
    }


def export_ar_aging_csv(invoices: Iterable, as_of_date: date | None = None) -> str:
    """Exports consolidated B2B invoices with AR aging buckets safely to CSV."""
    ref_day = as_of_date or date.today()
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow([
        'invoice_number', 'account_id', 'billing_period', 'status',
        'taxable_value', 'gst_total', 'net_payable', 'paid_amount',
        'balance_due', 'due_date', 'days_overdue', 'aging_bucket',
    ])
    for inv in invoices:
        bal = max(ZERO, Decimal(str(inv.net_payable or 0)) - Decimal(str(inv.paid_amount or 0)))
        gst_tot = _q(Decimal(str(inv.cgst_amount or 0)) + Decimal(str(inv.sgst_amount or 0)) + Decimal(str(inv.igst_amount or 0)))
        overdue = max(0, (ref_day - inv.due_date).days) if (inv.due_date and bal > ZERO) else 0
        if bal == ZERO:
            bucket = 'SETTLED'
        elif overdue == 0:
            bucket = 'CURRENT'
        elif overdue <= 30:
            bucket = '1-30_DAYS'
        elif overdue <= 60:
            bucket = '31-60_DAYS'
        else:
            bucket = '60+_DAYS'
        num = str(inv.invoice_number or '')
        if num and num[0] in ('=', '+', '-', '@'):
            num = "'" + num
        writer.writerow([
            num, inv.account_id, inv.billing_period, inv.status,
            f"{Decimal(str(inv.taxable_value or 0)):.2f}",
            f"{gst_tot:.2f}",
            f"{Decimal(str(inv.net_payable or 0)):.2f}",
            f"{Decimal(str(inv.paid_amount or 0)):.2f}",
            f"{bal:.2f}",
            inv.due_date.isoformat() if inv.due_date else '',
            overdue,
            bucket,
        ])
    return buf.getvalue()
