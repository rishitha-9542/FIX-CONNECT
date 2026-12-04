"""
FIXCONNECT - Supplier Scorecards Input Validators
"""

from datetime import date
from decimal import Decimal, InvalidOperation
import re
from typing import Any, Dict

from backend.domains.supplier_scorecards.models import CAPA_STATUSES, SUPPLIER_TIERS


class SupplierScorecardError(Exception):
    """Typed domain validation / workflow error for supplier scorecards."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


GSTIN_REGEX = re.compile(r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$')
PAN_REGEX = re.compile(r'^[A-Z]{5}[0-9]{4}[A-Z]$')
UDYAM_REGEX = re.compile(r'^[A-Z0-9-]{6,32}$')
PERIOD_MONTH_REGEX = re.compile(r'^(19|20)\d{2}-(0[1-9]|1[0-2])$')


def _parse_int(value: Any, field: str, *, min_val: int = 0, max_val: int | None = None) -> int:
    if isinstance(value, bool) or value is None or str(value).strip() == '':
        raise SupplierScorecardError(f"'{field}' must be an integer")
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise SupplierScorecardError(f"Invalid integer for '{field}'") from exc
    if parsed < min_val:
        raise SupplierScorecardError(f"'{field}' must be >= {min_val}")
    if max_val is not None and parsed > max_val:
        raise SupplierScorecardError(f"'{field}' must be <= {max_val}")
    return parsed


def _parse_dec(
    value: Any,
    field: str,
    *,
    min_val: Decimal = Decimal('0.00'),
    max_val: Decimal | None = None,
) -> Decimal:
    if isinstance(value, bool) or value is None or str(value).strip() == '':
        raise SupplierScorecardError(f"'{field}' is required")
    try:
        dec = Decimal(str(value)).quantize(Decimal('0.01'))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise SupplierScorecardError(f"Invalid decimal for '{field}'") from exc
    if dec < min_val:
        raise SupplierScorecardError(f"'{field}' must be >= {min_val}")
    if max_val is not None and dec > max_val:
        raise SupplierScorecardError(f"'{field}' must be <= {max_val}")
    return dec


def _parse_date(value: Any, field: str) -> date:
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or not value.strip():
        raise SupplierScorecardError(f"'{field}' is required (YYYY-MM-DD)")
    try:
        return date.fromisoformat(value.strip()[:10])
    except ValueError as exc:
        raise SupplierScorecardError(f"Invalid ISO date for '{field}'") from exc


def validate_supplier_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    legal_name = str(data.get('legal_name') or '').strip()
    if len(legal_name) < 2:
        raise SupplierScorecardError("legal_name must be at least 2 characters")

    gstin = str(data.get('gstin') or '').strip().upper()
    if not GSTIN_REGEX.match(gstin):
        raise SupplierScorecardError("gstin must be a valid 15-character India GSTIN")

    pan_raw = str(data.get('pan_number') or '').strip().upper()
    pan_number = pan_raw or None
    if pan_number and not PAN_REGEX.match(pan_number):
        raise SupplierScorecardError("pan_number must be a valid 10-character India PAN")

    udyam_raw = str(data.get('msme_udyam_ref') or '').strip().upper()
    msme_udyam_ref = udyam_raw or None
    if msme_udyam_ref and not UDYAM_REGEX.match(msme_udyam_ref):
        raise SupplierScorecardError("msme_udyam_ref contains invalid characters or length")

    credit_days = (
        _parse_int(data.get('credit_days'), 'credit_days', min_val=0, max_val=180)
        if data.get('credit_days') is not None
        else 30
    )

    tier = str(data.get('tier') or 'APPROVED').strip().upper()
    if tier not in SUPPLIER_TIERS or tier == 'BLACKLISTED':
        raise SupplierScorecardError(
            "tier must be one of ('PREFERRED', 'APPROVED', 'PROBATION') on onboarding"
        )

    supplier_code = str(data.get('supplier_code') or '').strip().upper() or None
    if supplier_code and len(supplier_code) < 3:
        raise SupplierScorecardError("supplier_code must be at least 3 characters if provided")

    kyc_verified = bool(data.get('kyc_verified', False))

    return {
        'supplier_code': supplier_code[:48] if supplier_code else None,
        'legal_name': legal_name[:160],
        'gstin': gstin,
        'pan_number': pan_number,
        'msme_udyam_ref': msme_udyam_ref[:32] if msme_udyam_ref else None,
        'kyc_verified': kyc_verified,
        'tier': tier,
        'credit_days': credit_days,
    }


def validate_kyc_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    kyc_val = data.get('kyc_verified', True)
    if not isinstance(kyc_val, bool):
        raise SupplierScorecardError("kyc_verified must be a boolean")

    pan_raw = str(data.get('pan_number') or '').strip().upper()
    pan_number = pan_raw or None
    if pan_number and not PAN_REGEX.match(pan_number):
        raise SupplierScorecardError("pan_number must be a valid 10-character India PAN")

    udyam_raw = str(data.get('msme_udyam_ref') or '').strip().upper()
    msme_udyam_ref = udyam_raw or None
    if msme_udyam_ref and not UDYAM_REGEX.match(msme_udyam_ref):
        raise SupplierScorecardError("msme_udyam_ref contains invalid characters or length")

    return {
        'kyc_verified': kyc_val,
        'pan_number': pan_number,
        'msme_udyam_ref': msme_udyam_ref[:32] if msme_udyam_ref else None,
    }


def validate_delivery_metric_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    period_month = str(data.get('period_month') or '').strip()
    if not PERIOD_MONTH_REGEX.match(period_month):
        raise SupplierScorecardError("period_month must match YYYY-MM (e.g. 2026-11)")

    total_orders = _parse_int(data.get('total_orders'), 'total_orders', min_val=1, max_val=1000000)
    on_time_orders = _parse_int(
        data.get('on_time_orders'),
        'on_time_orders',
        min_val=0,
        max_val=total_orders,
    )

    units_supplied = _parse_int(data.get('units_supplied'), 'units_supplied', min_val=1, max_val=100000000)
    defective_units = _parse_int(
        data.get('defective_units'),
        'defective_units',
        min_val=0,
        max_val=units_supplied,
    )

    invoice_accuracy_pct = _parse_dec(
        data.get('invoice_accuracy_pct') if data.get('invoice_accuracy_pct') is not None else '100.00',
        'invoice_accuracy_pct',
        min_val=Decimal('0.00'),
        max_val=Decimal('100.00'),
    )
    lead_time_avg_days = _parse_dec(
        data.get('lead_time_avg_days') if data.get('lead_time_avg_days') is not None else '1.00',
        'lead_time_avg_days',
        min_val=Decimal('0.00'),
        max_val=Decimal('365.00'),
    )

    return {
        'period_month': period_month,
        'total_orders': total_orders,
        'on_time_orders': on_time_orders,
        'units_supplied': units_supplied,
        'defective_units': defective_units,
        'invoice_accuracy_pct': invoice_accuracy_pct,
        'lead_time_avg_days': lead_time_avg_days,
    }


def validate_capa_issue_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    trigger_reason = str(data.get('trigger_reason') or '').strip()
    if len(trigger_reason) < 5:
        raise SupplierScorecardError("trigger_reason must be at least 5 characters")

    corrective_plan = str(data.get('corrective_plan') or '').strip() or None
    target_date = _parse_date(data.get('target_date'), 'target_date')

    return {
        'trigger_reason': trigger_reason[:255],
        'corrective_plan': corrective_plan,
        'target_date': target_date,
    }


def validate_capa_transition_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    status = str(data.get('status') or '').strip().upper()
    if status not in CAPA_STATUSES:
        raise SupplierScorecardError(f"status must be one of {CAPA_STATUSES}")

    corrective_plan = str(data.get('corrective_plan') or '').strip() or None
    return {
        'status': status,
        'corrective_plan': corrective_plan,
    }


def validate_blacklist_payload(data: Dict[str, Any]) -> str:
    reason = str(data.get('reason') or data.get('blacklist_reason') or '').strip()
    if len(reason) < 5:
        raise SupplierScorecardError("Blacklist reason must be at least 5 characters")
    return reason


def validate_reinstate_payload(data: Dict[str, Any]) -> str:
    target_tier = str(data.get('tier') or 'PROBATION').strip().upper()
    if target_tier not in ('PROBATION', 'APPROVED'):
        raise SupplierScorecardError("Reinstatement tier must be 'PROBATION' or 'APPROVED'")
    return target_tier
