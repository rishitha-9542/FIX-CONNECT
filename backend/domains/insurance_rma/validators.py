"""
FIXCONNECT - Insurance & OEM RMA Input Validators
"""

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Dict

from backend.domains.insurance_rma.models import (
    APPLIANCE_CATEGORIES,
    CLAIM_STATUSES,
    CLAIM_TYPES,
    COVERAGE_TIERS,
    RMA_FAULT_CODES,
    RMA_STATUSES,
    SETTLEMENT_MODES,
)


class InsuranceRMAError(Exception):
    """Domain validation / business rule error with HTTP status code."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def parse_decimal(value: Any, field: str, min_value: Decimal = Decimal('0.01')) -> Decimal:
    try:
        dec = Decimal(str(value)).quantize(Decimal('0.01'))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise InsuranceRMAError(f"Invalid decimal value for '{field}'") from exc
    if dec < min_value:
        raise InsuranceRMAError(f"'{field}' must be >= {min_value}")
    return dec


def parse_iso_date(value: Any, field: str) -> date:
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or not value.strip():
        raise InsuranceRMAError(f"'{field}' is required in YYYY-MM-DD format")
    try:
        return date.fromisoformat(value.strip()[:10])
    except ValueError as exc:
        raise InsuranceRMAError(f"Invalid ISO date for '{field}'") from exc


def validate_policy_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    category = str(data.get('appliance_category') or '').strip().upper()
    if category not in APPLIANCE_CATEGORIES:
        raise InsuranceRMAError(f"appliance_category must be one of {APPLIANCE_CATEGORIES}")

    tier = str(data.get('coverage_tier') or 'STANDARD_EXTENDED').strip().upper()
    if tier not in COVERAGE_TIERS:
        raise InsuranceRMAError(f"coverage_tier must be one of {COVERAGE_TIERS}")

    brand = str(data.get('brand_name') or '').strip()
    model = str(data.get('model_number') or '').strip()
    serial = str(data.get('serial_number') or '').strip().upper()
    if len(brand) < 2 or len(model) < 2 or len(serial) < 4:
        raise InsuranceRMAError("brand_name, model_number, and serial_number are required")

    invoice_value = parse_decimal(data.get('invoice_value'), 'invoice_value', min_value=Decimal('500.00'))
    purchase_date = parse_iso_date(data.get('purchase_date'), 'purchase_date')
    start_date = parse_iso_date(data.get('start_date') or date.today().isoformat(), 'start_date')
    if purchase_date > start_date:
        raise InsuranceRMAError("purchase_date cannot be after policy start_date")

    term_years = int(data.get('term_years') or 1)
    if term_years < 1 or term_years > 3:
        raise InsuranceRMAError("term_years must be between 1 and 3")

    return {
        'appliance_id': int(data['appliance_id']) if data.get('appliance_id') is not None else None,
        'appliance_category': category,
        'brand_name': brand[:80],
        'model_number': model[:80],
        'serial_number': serial[:80],
        'invoice_value': invoice_value,
        'purchase_date': purchase_date,
        'coverage_tier': tier,
        'start_date': start_date,
        'term_years': term_years,
    }


def validate_claim_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    claim_type = str(data.get('claim_type') or '').strip().upper()
    if claim_type not in CLAIM_TYPES:
        raise InsuranceRMAError(f"claim_type must be one of {CLAIM_TYPES}")

    incident_date = parse_iso_date(data.get('incident_date'), 'incident_date')
    description = str(data.get('description') or '').strip()
    if len(description) < 10:
        raise InsuranceRMAError("description must be at least 10 characters")

    claimed_amount = parse_decimal(data.get('claimed_amount'), 'claimed_amount', min_value=Decimal('100.00'))
    return {
        'policy_id': int(data.get('policy_id') or 0),
        'booking_id': str(data.get('booking_id') or '').strip() or None,
        'claim_type': claim_type,
        'incident_date': incident_date,
        'description': description,
        'claimed_amount': claimed_amount,
    }


def validate_claim_adjudication_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    target_status = str(data.get('target_status') or '').strip().upper()
    if target_status not in CLAIM_STATUSES:
        raise InsuranceRMAError(f"target_status must be one of {CLAIM_STATUSES}")
    notes = str(data.get('adjudicator_notes') or '').strip()
    override_payout = None
    if data.get('approved_payout') is not None:
        override_payout = parse_decimal(data.get('approved_payout'), 'approved_payout', min_value=Decimal('0.00'))
    return {
        'target_status': target_status,
        'adjudicator_notes': notes or None,
        'approved_payout': override_payout,
    }


def validate_rma_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    vendor = str(data.get('oem_vendor_name') or '').strip()
    sku = str(data.get('spare_part_sku') or '').strip().upper()
    desc = str(data.get('part_description') or '').strip()
    serial_or_batch = str(data.get('serial_or_batch_code') or '').strip().upper()
    if len(vendor) < 2 or len(sku) < 3 or len(desc) < 4 or len(serial_or_batch) < 3:
        raise InsuranceRMAError(
            "oem_vendor_name, spare_part_sku, part_description, and serial_or_batch_code are required"
        )
    fault_code = str(data.get('fault_code') or '').strip().upper()
    if fault_code not in RMA_FAULT_CODES:
        raise InsuranceRMAError(f"fault_code must be one of {RMA_FAULT_CODES}")

    quantity = int(data.get('quantity') or 1)
    if quantity < 1 or quantity > 500:
        raise InsuranceRMAError("quantity must be between 1 and 500")
    unit_cost = parse_decimal(data.get('unit_cost'), 'unit_cost', min_value=Decimal('1.00'))

    return {
        'oem_vendor_name': vendor[:100],
        'oem_ticket_ref': str(data.get('oem_ticket_ref') or '').strip()[:64] or None,
        'booking_id': str(data.get('booking_id') or '').strip()[:40] or None,
        'spare_part_sku': sku[:60],
        'part_description': desc[:180],
        'serial_or_batch_code': serial_or_batch[:80],
        'fault_code': fault_code,
        'quantity': quantity,
        'unit_cost': unit_cost,
        'courier_awb': str(data.get('courier_awb') or '').strip()[:64] or None,
    }


def validate_rma_transition(data: Dict[str, Any]) -> Dict[str, Any]:
    target = str(data.get('return_status') or '').strip().upper()
    if target not in RMA_STATUSES:
        raise InsuranceRMAError(f"return_status must be one of {RMA_STATUSES}")
    return {
        'return_status': target,
        'courier_awb': str(data.get('courier_awb') or '').strip()[:64] or None,
        'oem_ticket_ref': str(data.get('oem_ticket_ref') or '').strip()[:64] or None,
    }


def validate_vendor_credit_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    mode = str(data.get('settlement_mode') or '').strip().upper()
    if mode not in SETTLEMENT_MODES:
        raise InsuranceRMAError(f"settlement_mode must be one of {SETTLEMENT_MODES}")
    credit_amount = parse_decimal(data.get('credit_amount'), 'credit_amount', min_value=Decimal('0.01'))
    return {
        'credit_amount': credit_amount,
        'settlement_mode': mode,
        'notes': str(data.get('notes') or '').strip() or None,
    }
