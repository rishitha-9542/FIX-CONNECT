"""
FIXCONNECT - GST Tax Compliance Validators & Exceptions
"""

import re


GSTIN_RE = re.compile(r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$')
HSN_SAC_RE = re.compile(r'^[0-9]{4,8}$')
PERIOD_RE = re.compile(r'^20[0-9]{2}-(0[1-9]|1[0-2])$')
ALLOWED_GST_RATES = {0.0, 5.0, 12.0, 18.0, 28.0}


class GstComplianceError(Exception):
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class GstValidationError(GstComplianceError):
    status_code = 422


class GstNotFoundError(GstComplianceError):
    status_code = 404


def validate_gstin(gstin: str) -> str:
    clean = str(gstin or '').strip().upper()
    if not GSTIN_RE.match(clean):
        raise GstValidationError(f"Invalid 15-character Indian GSTIN '{gstin}'")
    return clean


def validate_hsn_sac_payload(data: dict) -> dict:
    code = str(data.get('code') or '').strip()
    if not HSN_SAC_RE.match(code):
        raise GstValidationError("HSN/SAC code must be 4-8 numeric digits")
    code_type = str(data.get('code_type') or 'SAC').strip().upper()
    if code_type not in {'HSN', 'SAC'}:
        raise GstValidationError("code_type must be HSN or SAC")
    desc = str(data.get('description') or '').strip()
    if len(desc) < 4:
        raise GstValidationError("description must be at least 4 characters")
    rate = float(data.get('gst_rate_pct', 18.0))
    if rate not in ALLOWED_GST_RATES:
        raise GstValidationError("gst_rate_pct must be one of 0, 5, 12, 18, 28")
    return {'code': code, 'code_type': code_type, 'description': desc[:200], 'gst_rate_pct': rate}


def validate_period(period: str) -> str:
    clean = str(period or '').strip()
    if not PERIOD_RE.match(clean):
        raise GstValidationError("filing_period must use YYYY-MM format")
    return clean


def validate_invoice_payload(data: dict) -> dict:
    booking_id = str(data.get('booking_id') or '').strip()
    if len(booking_id) < 3:
        raise GstValidationError("booking_id is required")
    period = validate_period(data.get('filing_period') or '2026-12')

    supplier_state = str(data.get('supplier_state_code') or '37').strip().zfill(2)
    recipient_state = str(data.get('recipient_state_code') or supplier_state).strip().zfill(2)
    recipient_gstin = None
    supply_category = 'B2C'
    if data.get('recipient_gstin'):
        recipient_gstin = validate_gstin(data['recipient_gstin'])
        recipient_state = recipient_gstin[:2]
        supply_category = 'B2B'

    hsn_sac = str(data.get('hsn_sac_code') or '998717').strip()
    if not HSN_SAC_RE.match(hsn_sac):
        raise GstValidationError("hsn_sac_code must be 4-8 digits")

    try:
        taxable = round(float(data.get('taxable_value_inr')), 2)
        gst_rate = float(data.get('gst_rate_pct', 18.0))
    except (TypeError, ValueError) as exc:
        raise GstValidationError("taxable_value_inr and gst_rate_pct must be numeric") from exc

    if taxable <= 0.0:
        raise GstValidationError("taxable_value_inr must be greater than zero")
    if gst_rate not in ALLOWED_GST_RATES:
        raise GstValidationError("gst_rate_pct must be one of 0, 5, 12, 18, 28")

    return {
        'booking_id': booking_id[:32],
        'filing_period': period,
        'supply_category': supply_category,
        'supplier_state_code': supplier_state,
        'recipient_state_code': recipient_state,
        'recipient_gstin': recipient_gstin,
        'hsn_sac_code': hsn_sac,
        'taxable_value_inr': taxable,
        'gst_rate_pct': gst_rate,
    }
