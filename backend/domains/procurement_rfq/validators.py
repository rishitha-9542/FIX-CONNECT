"""
FIXCONNECT - Procurement RFQ Input Validators
"""

from datetime import date
from decimal import Decimal, InvalidOperation
import re
from typing import Any, Dict

from backend.domains.procurement_rfq.models import OEM_TIERS


class ProcurementRFQError(Exception):
    """Typed domain validation error for RFQ & Rate Contract operations."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


GSTIN_REGEX = re.compile(r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$')


def _parse_dec(val: Any, field: str, min_val: Decimal = Decimal('0.01')) -> Decimal:
    try:
        dec = Decimal(str(val)).quantize(Decimal('0.01'))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ProcurementRFQError(f"Invalid decimal for '{field}'") from exc
    if dec < min_val:
        raise ProcurementRFQError(f"'{field}' must be >= {min_val}")
    return dec


def _parse_date(val: Any, field: str) -> date:
    if isinstance(val, date):
        return val
    if not isinstance(val, str) or not val.strip():
        raise ProcurementRFQError(f"'{field}' is required (YYYY-MM-DD)")
    try:
        return date.fromisoformat(val.strip()[:10])
    except ValueError as exc:
        raise ProcurementRFQError(f"Invalid ISO date for '{field}'") from exc


def validate_rfq_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    title = str(data.get('title') or '').strip()
    sku = str(data.get('sku') or '').strip().upper()
    desc = str(data.get('part_description') or '').strip()
    if len(title) < 4 or len(sku) < 3 or len(desc) < 4:
        raise ProcurementRFQError("title, sku, and part_description are required")

    qty = int(data.get('quantity_requested') or 0)
    if qty < 1 or qty > 50000:
        raise ProcurementRFQError("quantity_requested must be between 1 and 50000")

    target_price = _parse_dec(data.get('target_unit_price'), 'target_unit_price')
    deadline = _parse_date(data.get('bidding_deadline'), 'bidding_deadline')

    pw = int(data.get('price_weight_pct') if data.get('price_weight_pct') is not None else 55)
    lw = int(data.get('lead_time_weight_pct') if data.get('lead_time_weight_pct') is not None else 25)
    qw = int(data.get('quality_weight_pct') if data.get('quality_weight_pct') is not None else 20)
    if min(pw, lw, qw) < 0 or (pw + lw + qw) != 100:
        raise ProcurementRFQError("Evaluation weights (price + lead_time + quality) must sum to 100")

    return {
        'title': title[:160],
        'sku': sku[:60],
        'part_description': desc[:180],
        'quantity_requested': qty,
        'target_unit_price': target_price,
        'delivery_hub_code': str(data.get('delivery_hub_code') or 'VJA-HUB-01').strip().upper()[:32],
        'bidding_deadline': deadline,
        'price_weight_pct': pw,
        'lead_time_weight_pct': lw,
        'quality_weight_pct': qw,
    }


def validate_bid_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    vendor = str(data.get('vendor_name') or '').strip()
    if len(vendor) < 2:
        raise ProcurementRFQError("vendor_name is required")

    gstin = str(data.get('vendor_gstin') or '').strip().upper() or None
    if gstin and not GSTIN_REGEX.match(gstin):
        raise ProcurementRFQError("vendor_gstin format is invalid")

    unit_price = _parse_dec(data.get('quoted_unit_price'), 'quoted_unit_price')
    gst_pct = _parse_dec(data.get('gst_pct') if data.get('gst_pct') is not None else '18.00', 'gst_pct', min_val=Decimal('0.00'))
    if gst_pct > Decimal('28.00'):
        raise ProcurementRFQError("gst_pct cannot exceed 28%")

    lead_days = int(data.get('lead_time_days') or 0)
    if lead_days < 1 or lead_days > 180:
        raise ProcurementRFQError("lead_time_days must be between 1 and 180")

    warranty = int(data.get('warranty_months') or 6)
    tier = str(data.get('oem_tier') or 'AUTHORIZED_DIST').strip().upper()
    if tier not in OEM_TIERS:
        raise ProcurementRFQError(f"oem_tier must be one of {OEM_TIERS}")

    return {
        'vendor_name': vendor[:120],
        'vendor_gstin': gstin,
        'quoted_unit_price': unit_price,
        'gst_pct': gst_pct,
        'lead_time_days': lead_days,
        'warranty_months': warranty,
        'oem_tier': tier,
        'notes': str(data.get('notes') or '').strip() or None,
    }
