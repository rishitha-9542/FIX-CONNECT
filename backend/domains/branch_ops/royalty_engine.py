"""
FIXCONNECT - Franchise Royalty & Statutory Settlement Engine
Uses exact Decimal arithmetic with ROUND_HALF_UP for all financial computations:
parts passthrough deduction, tiered royalty fees, marketing fund fee,
18% GST on platform fees, Section 194H/194C TDS withholding, and net remittance.
"""

import csv
import io
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Iterable

from backend.domains.branch_ops.validators import BranchValidationError, validate_percentage


TWO_PLACES = Decimal('0.01')
HUNDRED = Decimal('100.00')
GST_ON_FEES_RATE = Decimal('0.18')
VOLUME_TIER_THRESHOLD = Decimal('500000.00')
VOLUME_TIER_DISCOUNT_PCT = Decimal('2.00')


def _to_money(value, field_name: str) -> Decimal:
    """Converts a numeric input into a non-negative 2-decimal-place Decimal."""
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise BranchValidationError(f"{field_name} must be a valid monetary number.")
    if not dec.is_finite() or dec < Decimal('0'):
        raise BranchValidationError(f"{field_name} must be a finite non-negative amount.")
    return dec.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def _q(value: Decimal) -> Decimal:
    """Rounds a Decimal to 2 decimal places using ROUND_HALF_UP."""
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def _sanitize_csv_cell(value) -> str:
    """Neutralizes spreadsheet formula injection on string CSV cells."""
    text = '' if value is None else str(value)
    if text and text[0] in ('=', '+', '-', '@', '\t', '\r'):
        return "'" + text
    return text


def period_to_calendar_quarter(period_month: str) -> str:
    """Maps YYYY-MM to YYYY-Q# calendar quarter label."""
    if not period_month or '-' not in period_month:
        return 'UNKNOWN'
    year_str, month_str = period_month.split('-', 1)
    try:
        month = int(month_str)
    except ValueError:
        return 'UNKNOWN'
    quarter = ((month - 1) // 3) + 1
    return f"{year_str}-Q{quarter}"


def calculate_royalty_breakdown(
    gross_revenue,
    parts_passthrough=0,
    royalty_rate_pct=12,
    marketing_fund_pct=2,
    tds_rate_pct=5,
    apply_volume_tiers: bool = True,
) -> dict:
    """
    Computes exact franchise royalty settlement lines in Decimal precision.

    Rules:
    1. parts_passthrough is capped at gross_revenue so commissionable_revenue >= 0.
    2. commissionable_revenue = gross_revenue - parts_capped.
    3. royalty_fee uses base royalty_rate_pct up to ₹5,00,000 commissionable revenue;
       when apply_volume_tiers=True, incremental revenue above ₹5,00,000 receives
       a 2.00 percentage-point volume discount (floored at 0%).
    4. marketing_fee = commissionable_revenue * (marketing_fund_pct / 100).
    5. gst_on_fees = 18% of (royalty_fee + marketing_fee).
    6. tds_withheld = commissionable_revenue * (tds_rate_pct / 100) (Sec 194H/194C).
    7. net_franchise_remittance = gross_revenue - (royalty_fee + marketing_fee + gst_on_fees + tds_withheld).
    """
    gross = _to_money(gross_revenue, 'gross_revenue')
    parts_raw = _to_money(parts_passthrough, 'parts_passthrough')
    royalty_pct = validate_percentage(royalty_rate_pct, 'royalty_rate_pct', Decimal('0'), Decimal('50'))
    marketing_pct = validate_percentage(marketing_fund_pct, 'marketing_fund_pct', Decimal('0'), Decimal('25'))
    tds_pct = validate_percentage(tds_rate_pct, 'tds_rate_pct', Decimal('0'), Decimal('30'))

    parts_capped = min(parts_raw, gross)
    commissionable = _q(gross - parts_capped)

    if apply_volume_tiers and commissionable > VOLUME_TIER_THRESHOLD:
        base_slice = VOLUME_TIER_THRESHOLD
        excess_slice = commissionable - VOLUME_TIER_THRESHOLD
        excess_rate = max(Decimal('0.00'), royalty_pct - VOLUME_TIER_DISCOUNT_PCT)
        royalty_fee = _q(
            (base_slice * royalty_pct / HUNDRED) + (excess_slice * excess_rate / HUNDRED)
        )
        tier_applied = True
    else:
        royalty_fee = _q(commissionable * royalty_pct / HUNDRED)
        tier_applied = False

    marketing_fee = _q(commissionable * marketing_pct / HUNDRED)
    platform_fees = _q(royalty_fee + marketing_fee)
    gst_on_fees = _q(platform_fees * GST_ON_FEES_RATE)
    tds_withheld = _q(commissionable * tds_pct / HUNDRED)
    total_deductions = _q(platform_fees + gst_on_fees + tds_withheld)
    net_remittance = _q(gross - total_deductions)

    return {
        'gross_revenue': gross,
        'parts_passthrough_requested': parts_raw,
        'parts_passthrough': parts_capped,
        'parts_passthrough_capped': parts_raw > gross,
        'commissionable_revenue': commissionable,
        'royalty_rate_pct': royalty_pct,
        'marketing_fund_pct': marketing_pct,
        'tds_rate_pct': tds_pct,
        'volume_tier_applied': tier_applied,
        'royalty_fee': royalty_fee,
        'marketing_fee': marketing_fee,
        'platform_fees_subtotal': platform_fees,
        'gst_on_fees': gst_on_fees,
        'tds_withheld': tds_withheld,
        'total_deductions': total_deductions,
        'net_franchise_remittance': net_remittance,
    }


def serialize_breakdown_preview(breakdown: dict) -> dict:
    """Converts Decimal fields in breakdown to JSON-friendly floats and exact strings."""
    return {
        key: (float(val) if isinstance(val, Decimal) else val)
        for key, val in breakdown.items()
    }


def build_quarterly_csv_rows(settlements: Iterable) -> list[dict]:
    """Formats settlement ORM records into flat quarterly export dictionaries."""
    rows = []
    for item in settlements:
        branch = getattr(item, 'branch', None)
        rows.append({
            'settlement_code': item.settlement_code,
            'branch_code': branch.branch_code if branch else '',
            'branch_name': branch.name if branch else '',
            'period_month': item.period_month,
            'quarter': period_to_calendar_quarter(item.period_month),
            'status': item.status,
            'gross_revenue': f"{Decimal(str(item.gross_revenue or 0)):.2f}",
            'parts_passthrough': f"{Decimal(str(item.parts_passthrough or 0)):.2f}",
            'commissionable_revenue': f"{Decimal(str(item.commissionable_revenue or 0)):.2f}",
            'royalty_fee': f"{Decimal(str(item.royalty_fee or 0)):.2f}",
            'marketing_fee': f"{Decimal(str(item.marketing_fee or 0)):.2f}",
            'gst_on_fees': f"{Decimal(str(item.gst_on_fees or 0)):.2f}",
            'tds_withheld': f"{Decimal(str(item.tds_withheld or 0)):.2f}",
            'net_franchise_remittance': f"{Decimal(str(item.net_franchise_remittance or 0)):.2f}",
            'utr_reference': item.utr_reference or '',
            'settled_at': item.settled_at.isoformat() if item.settled_at else '',
        })
    return rows


CSV_HEADERS = [
    'settlement_code',
    'branch_code',
    'branch_name',
    'period_month',
    'quarter',
    'status',
    'gross_revenue',
    'parts_passthrough',
    'commissionable_revenue',
    'royalty_fee',
    'marketing_fee',
    'gst_on_fees',
    'tds_withheld',
    'net_franchise_remittance',
    'utr_reference',
    'settled_at',
]


def export_royalties_csv(settlements: Iterable) -> str:
    """Generates RFC-4180 CSV text for branch royalty settlements."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow(CSV_HEADERS)
    for row in build_quarterly_csv_rows(settlements):
        writer.writerow([_sanitize_csv_cell(row[col]) for col in CSV_HEADERS])
    return buf.getvalue()
