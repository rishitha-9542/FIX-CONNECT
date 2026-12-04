"""
FIXCONNECT - GRN Warehouse Validators
"""

from decimal import Decimal, InvalidOperation
from typing import Any, Dict

from backend.domains.grn_warehouse.models import BIN_ZONES, VARIANCE_STATUSES


class GRNWarehouseError(Exception):
    """Typed domain validation error for GRN receiving & bin putaway."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_bin_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    bin_code = str(data.get('bin_code') or '').strip().upper()
    zone = str(data.get('zone_type') or 'SMALL_PARTS_SHELF').strip().upper()
    aisle = str(data.get('aisle') or '').strip().upper()
    rack = str(data.get('rack_level') or '').strip().upper()
    if len(bin_code) < 3 or not aisle or not rack:
        raise GRNWarehouseError("bin_code, aisle, and rack_level are required")
    if zone not in BIN_ZONES:
        raise GRNWarehouseError(f"zone_type must be one of {BIN_ZONES}")
    cap = int(data.get('capacity_units') or 100)
    if cap < 1 or cap > 10000:
        raise GRNWarehouseError("capacity_units must be between 1 and 10000")
    return {
        'bin_code': bin_code[:40],
        'warehouse_code': str(data.get('warehouse_code') or 'VJA-HUB-01').strip().upper()[:32],
        'zone_type': zone,
        'aisle': aisle[:16],
        'rack_level': rack[:16],
        'capacity_units': cap,
    }


def validate_grn_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    po_ref = str(data.get('po_reference') or '').strip().upper()
    vendor = str(data.get('vendor_name') or '').strip()
    inv = str(data.get('invoice_number') or '').strip().upper()
    sku = str(data.get('sku') or '').strip().upper()
    desc = str(data.get('part_description') or '').strip()
    if len(po_ref) < 3 or len(vendor) < 2 or len(inv) < 3 or len(sku) < 3 or len(desc) < 3:
        raise GRNWarehouseError("po_reference, vendor_name, invoice_number, sku, and part_description are required")

    expected = int(data.get('expected_qty') or 0)
    received = int(data.get('received_qty') if data.get('received_qty') is not None else expected)
    if expected < 1 or received < 0 or received > expected * 2:
        raise GRNWarehouseError("expected_qty must be >= 1 and received_qty must be non-negative")

    try:
        unit_cost = Decimal(str(data.get('unit_cost') or '0')).quantize(Decimal('0.01'))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise GRNWarehouseError("Invalid unit_cost decimal") from exc
    if unit_cost <= Decimal('0.00'):
        raise GRNWarehouseError("unit_cost must be > 0")

    return {
        'po_reference': po_ref[:48],
        'vendor_name': vendor[:120],
        'invoice_number': inv[:64],
        'sku': sku[:60],
        'part_description': desc[:180],
        'expected_qty': expected,
        'received_qty': received,
        'unit_cost': unit_cost,
        'warehouse_code': str(data.get('warehouse_code') or 'VJA-HUB-01').strip().upper()[:32],
    }


def validate_qc_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    defects = int(data.get('defects_found') or 0)
    if defects < 0:
        raise GRNWarehouseError("defects_found cannot be negative")
    aql = float(data.get('aql_threshold_pct') if data.get('aql_threshold_pct') is not None else 2.5)
    if aql < 0.0 or aql > 25.0:
        raise GRNWarehouseError("aql_threshold_pct must be between 0.0 and 25.0")
    sample_override = int(data['sample_size']) if data.get('sample_size') is not None else None
    if sample_override is not None and sample_override < 1:
        raise GRNWarehouseError("sample_size must be >= 1")
    return {
        'defects_found': defects,
        'aql_threshold_pct': aql,
        'sample_size': sample_override,
        'target_bin_id': int(data['target_bin_id']) if data.get('target_bin_id') else None,
        'notes': str(data.get('notes') or '').strip() or None,
    }


def validate_claim_status(status: str) -> str:
    st = str(status or '').strip().upper()
    if st not in VARIANCE_STATUSES:
        raise GRNWarehouseError(f"status must be one of {VARIANCE_STATUSES}")
    return st
