"""
FIXCONNECT - Parts Serialization Validators
"""

from decimal import Decimal, InvalidOperation
from typing import Any, Dict

from backend.domains.parts_serialization.models import (
    DEFECT_CATEGORIES,
    QUARANTINE_DISPOSITIONS,
    SEVERITY_LEVELS,
)


class PartsSerializationError(Exception):
    """Typed domain validation error for serialized custody operations."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_mint_batch_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    sku = str(data.get('sku') or '').strip().upper()
    part_name = str(data.get('part_name') or '').strip()
    batch = str(data.get('batch_number') or '').strip().upper()
    warehouse = str(data.get('warehouse_code') or 'VJA-HUB-01').strip().upper()
    if len(sku) < 3 or len(part_name) < 3 or len(batch) < 3:
        raise PartsSerializationError("sku, part_name, and batch_number are required")

    count = int(data.get('quantity') or 1)
    start_seq = int(data.get('start_sequence') or 1)
    if count < 1 or count > 50:
        raise PartsSerializationError("quantity per mint batch must be between 1 and 50")
    if start_seq < 1:
        raise PartsSerializationError("start_sequence must be >= 1")

    try:
        unit_cost = Decimal(str(data.get('unit_cost') or '100.00')).quantize(Decimal('0.01'))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise PartsSerializationError("Invalid unit_cost decimal") from exc
    if unit_cost <= Decimal('0.00'):
        raise PartsSerializationError("unit_cost must be > 0")

    warranty_months = int(data.get('warranty_months') or 6)
    if warranty_months < 1 or warranty_months > 60:
        raise PartsSerializationError("warranty_months must be between 1 and 60")

    return {
        'sku': sku[:60],
        'part_name': part_name[:160],
        'batch_number': batch[:60],
        'warehouse_code': warehouse[:32],
        'quantity': count,
        'start_sequence': start_seq,
        'unit_cost': unit_cost,
        'warranty_months': warranty_months,
    }


def validate_van_issue_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    tech_id = int(data.get('technician_id') or 0)
    van_code = str(data.get('van_code') or '').strip().upper()
    if tech_id <= 0 or len(van_code) < 3:
        raise PartsSerializationError("technician_id and van_code are required")
    max_hold = int(data.get('max_hold_days') or 14)
    if max_hold < 1 or max_hold > 60:
        raise PartsSerializationError("max_hold_days must be between 1 and 60")
    return {'technician_id': tech_id, 'van_code': van_code[:32], 'max_hold_days': max_hold}


def validate_quarantine_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    cat = str(data.get('defect_category') or '').strip().upper()
    if cat not in DEFECT_CATEGORIES:
        raise PartsSerializationError(f"defect_category must be one of {DEFECT_CATEGORIES}")
    severity = str(data.get('severity') or 'MEDIUM').strip().upper()
    if severity not in SEVERITY_LEVELS:
        raise PartsSerializationError(f"severity must be one of {SEVERITY_LEVELS}")
    return {
        'defect_category': cat,
        'severity': severity,
        'batch_recall_flag': bool(data.get('batch_recall_flag', severity == 'CRITICAL')),
        'reason_notes': str(data.get('reason_notes') or '').strip() or None,
    }


def validate_disposition_payload(data: Dict[str, Any]) -> str:
    disp = str(data.get('disposition') or '').strip().upper()
    if disp not in QUARANTINE_DISPOSITIONS or disp == 'PENDING_QC':
        raise PartsSerializationError("disposition must be RETURN_TO_OEM_RMA, SCRAP_DISPOSED, or RELEASED_GOOD")
    return disp
