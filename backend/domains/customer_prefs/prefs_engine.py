"""
FIXCONNECT - Customer Preferences Business Engine
Municipal zone classification, atomic default-address toggling,
delegate ceiling enforcement, estimate approval cap checks & booking prefill.
"""

from decimal import Decimal

from backend.extensions import db
from backend.domains.customer_prefs.models import (
    BookingPreferenceTemplate,
    CustomerSavedAddress,
    HouseholdDelegate,
)
from backend.domains.customer_prefs.validators import (
    PrefsStateError,
    PrefsValidationError,
    parse_decimal_inr,
    validate_indian_pincode,
)

MAX_DELEGATES = 5
MAX_ESTIMATE_APPROVAL_LIMIT_INR = Decimal('50000.00')

VIJAYAWADA_CORE_MIN = 520001
VIJAYAWADA_CORE_MAX = 520015

ZONE_METADATA = {
    'VIJAYAWADA_CORE': {
        'zone': 'VIJAYAWADA_CORE',
        'label': 'Vijayawada Core Municipal Limits',
        'dispatch_sla_minutes': 60,
        'express_eligible': True,
        'coverage_note': 'Priority doorstep technician dispatch across central Vijayawada (520001-520015).',
    },
    'VIJAYAWADA_PERI_URBAN': {
        'zone': 'VIJAYAWADA_PERI_URBAN',
        'label': 'Vijayawada Peri-Urban & Capital Region',
        'dispatch_sla_minutes': 90,
        'express_eligible': False,
        'coverage_note': 'Standard same-day coverage across 521xxx peri-urban mandals and corridors.',
    },
    'EXTERNAL_SERVICE_ZONE': {
        'zone': 'EXTERNAL_SERVICE_ZONE',
        'label': 'External / Extended Service Zone',
        'dispatch_sla_minutes': 180,
        'express_eligible': False,
        'coverage_note': 'Scheduled slot dispatch; technician availability confirmed prior to visit.',
    },
}


def classify_municipal_zone(pincode: str) -> str:
    """
    Classifies a validated 6-digit Indian PIN code into FixConnect municipal service zones:
    - 520001..520015 -> VIJAYAWADA_CORE
    - 521*           -> VIJAYAWADA_PERI_URBAN
    - anything else  -> EXTERNAL_SERVICE_ZONE
    """
    normalized_pin = validate_indian_pincode(pincode)
    pin_num = int(normalized_pin)
    if VIJAYAWADA_CORE_MIN <= pin_num <= VIJAYAWADA_CORE_MAX:
        return 'VIJAYAWADA_CORE'
    if normalized_pin.startswith('521'):
        return 'VIJAYAWADA_PERI_URBAN'
    return 'EXTERNAL_SERVICE_ZONE'


def get_zone_metadata(zone: str) -> dict:
    """Returns dispatch SLA and coverage metadata for a municipal zone."""
    return dict(ZONE_METADATA.get(zone, ZONE_METADATA['EXTERNAL_SERVICE_ZONE']))


def validate_estimate_approval_cap(
    can_approve_estimates: bool,
    raw_limit,
    max_cap_inr: Decimal = MAX_ESTIMATE_APPROVAL_LIMIT_INR,
) -> Decimal:
    """
    Validates a delegate's estimate approval cap against business rules:
    - If `can_approve_estimates` is False, `max_approval_limit_inr` must be 0.00.
    - If `can_approve_estimates` is True, `max_approval_limit_inr` must be > 0.00 and <= max_cap_inr.
    """
    limit = parse_decimal_inr(raw_limit, 'max_approval_limit_inr')
    if not can_approve_estimates:
        if limit > Decimal('0.00'):
            raise PrefsValidationError(
                "max_approval_limit_inr must be 0.00 when can_approve_estimates is false."
            )
        return Decimal('0.00')

    if limit <= Decimal('0.00'):
        raise PrefsValidationError(
            "max_approval_limit_inr must be greater than 0.00 when can_approve_estimates is enabled."
        )
    if limit > max_cap_inr:
        raise PrefsValidationError(
            f"max_approval_limit_inr cannot exceed Rs {max_cap_inr:,.2f}."
        )
    return limit


def set_default_address_atomic(
    customer_id: int,
    address: CustomerSavedAddress,
) -> CustomerSavedAddress:
    """
    Atomically marks `address` as the single default active address for `customer_id`,
    clearing `is_default` on all other addresses belonging to the customer.
    """
    if not address.active:
        raise PrefsStateError("Inactive addresses cannot be set as the default address.")

    (
        CustomerSavedAddress.query
        .filter(
            CustomerSavedAddress.customer_id == customer_id,
            CustomerSavedAddress.id != address.id,
            CustomerSavedAddress.is_default.is_(True),
        )
        .update({CustomerSavedAddress.is_default: False}, synchronize_session='fetch')
    )
    address.is_default = True
    db.session.flush()
    return address


def ensure_fallback_default_address(customer_id: int) -> CustomerSavedAddress | None:
    """
    Ensures that if a customer still has active saved addresses after deleting a default,
    the most recently updated active address becomes the new default.
    """
    current_default = (
        CustomerSavedAddress.query
        .filter_by(customer_id=customer_id, active=True, is_default=True)
        .first()
    )
    if current_default is not None:
        return current_default

    candidate = (
        CustomerSavedAddress.query
        .filter_by(customer_id=customer_id, active=True)
        .order_by(CustomerSavedAddress.updated_at.desc(), CustomerSavedAddress.id.desc())
        .first()
    )
    if candidate is None:
        return None
    return set_default_address_atomic(customer_id, candidate)


def enforce_delegate_ceiling(customer_id: int, max_delegates: int = MAX_DELEGATES) -> int:
    """
    Enforces the per-customer ceiling of active household delegates (default 5).
    Returns the current active delegate count when under the limit.
    """
    active_count = (
        HouseholdDelegate.query
        .filter_by(customer_id=customer_id, active=True)
        .count()
    )
    if active_count >= max_delegates:
        raise PrefsStateError(
            f"Maximum household delegate limit ({max_delegates}) reached. Deactivate an existing delegate before adding a new one."
        )
    return active_count


def evaluate_delegate_estimate_authority(
    delegate: HouseholdDelegate,
    estimate_amount_inr,
) -> dict:
    """
    Evaluates whether a household delegate is authorized to approve a repair estimate
    of `estimate_amount_inr`.
    """
    amount = parse_decimal_inr(estimate_amount_inr, 'estimate_amount_inr')
    if amount <= Decimal('0.00'):
        raise PrefsValidationError("estimate_amount_inr must be greater than 0.00.")

    cap = Decimal(str(delegate.max_approval_limit_inr or '0.00')).quantize(Decimal('0.01'))

    if not delegate.active:
        return {
            'authorized': False,
            'reason': 'DELEGATE_INACTIVE',
            'delegate_id': delegate.id,
            'estimate_amount_inr': float(amount),
            'max_approval_limit_inr': float(cap),
            'remaining_headroom_inr': 0.0,
        }

    if not delegate.can_approve_estimates:
        return {
            'authorized': False,
            'reason': 'APPROVAL_PERMISSION_DISABLED',
            'delegate_id': delegate.id,
            'estimate_amount_inr': float(amount),
            'max_approval_limit_inr': float(cap),
            'remaining_headroom_inr': 0.0,
        }

    if not delegate.verified_otp_flag:
        return {
            'authorized': False,
            'reason': 'OTP_VERIFICATION_REQUIRED',
            'delegate_id': delegate.id,
            'estimate_amount_inr': float(amount),
            'max_approval_limit_inr': float(cap),
            'remaining_headroom_inr': float(max(Decimal('0.00'), cap - amount)),
        }

    if amount > cap:
        return {
            'authorized': False,
            'reason': 'EXCEEDS_APPROVAL_CAP',
            'delegate_id': delegate.id,
            'estimate_amount_inr': float(amount),
            'max_approval_limit_inr': float(cap),
            'remaining_headroom_inr': float(cap - amount),
        }

    return {
        'authorized': True,
        'reason': 'AUTHORIZED',
        'delegate_id': delegate.id,
        'estimate_amount_inr': float(amount),
        'max_approval_limit_inr': float(cap),
        'remaining_headroom_inr': float(cap - amount),
    }


def build_booking_prefill_summary(customer_id: int, template_id: int | None = None) -> dict:
    """
    Combines default address, zone coverage metadata, active delegates, and booking templates
    into a unified booking prefill summary for the customer UI and booking checkout flow.
    """
    addresses = (
        CustomerSavedAddress.query
        .filter_by(customer_id=customer_id, active=True)
        .order_by(CustomerSavedAddress.is_default.desc(), CustomerSavedAddress.updated_at.desc(), CustomerSavedAddress.id.desc())
        .all()
    )
    default_address = next((a for a in addresses if a.is_default), addresses[0] if addresses else None)

    delegates = (
        HouseholdDelegate.query
        .filter_by(customer_id=customer_id, active=True)
        .order_by(HouseholdDelegate.emergency_contact.desc(), HouseholdDelegate.id.asc())
        .all()
    )

    templates = (
        BookingPreferenceTemplate.query
        .filter_by(customer_id=customer_id)
        .order_by(BookingPreferenceTemplate.created_at.desc(), BookingPreferenceTemplate.id.desc())
        .all()
    )

    selected_template = None
    if template_id is not None:
        selected_template = next((t for t in templates if t.id == template_id), None)
    elif templates:
        selected_template = templates[0]

    resolved_address = (
        selected_template.address
        if selected_template and selected_template.address and selected_template.address.active
        else default_address
    )
    zone_info = get_zone_metadata(resolved_address.municipal_zone) if resolved_address else None

    return {
        'customer_id': customer_id,
        'default_address': default_address.to_dict() if default_address else None,
        'resolved_booking_address': resolved_address.to_dict() if resolved_address else None,
        'zone_coverage': zone_info,
        'selected_template': selected_template.to_dict(include_address=True) if selected_template else None,
        'emergency_contacts': [d.to_dict() for d in delegates if d.emergency_contact],
        'approval_delegates': [d.to_dict() for d in delegates if d.can_approve_estimates],
        'counts': {
            'active_addresses': len(addresses),
            'active_delegates': len(delegates),
            'max_delegates': MAX_DELEGATES,
            'remaining_delegate_slots': max(0, MAX_DELEGATES - len(delegates)),
            'templates': len(templates),
        },
    }
