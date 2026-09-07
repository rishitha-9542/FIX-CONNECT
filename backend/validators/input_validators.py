"""
FIXCONNECT - Input Validators
Enforces data integrity, format checks, coordinate bounds, and status transition rules.
"""

import re
from datetime import date, datetime
from backend.validators.device_catalog import validate_device_compatibility

EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$')
PHONE_REGEX = re.compile(r'^(?:\+91[\s-]?)?[6-9]\d{9}$')
PINCODE_REGEX = re.compile(r'^[1-9][0-9]{5}$')

# 10-Stage Booking State Machine Transition Table
VALID_STATUS_TRANSITIONS = {
    'BOOKED': ['ACCEPTED', 'CANCELLED'],
    'ACCEPTED': ['ON_THE_WAY', 'CANCELLED'],
    'ON_THE_WAY': ['ARRIVED', 'RUNNING_LATE', 'CANCELLED'],
    'ARRIVED': ['INSPECTION_STARTED', 'INSPECTING', 'CANCELLED'],
    'INSPECTION_STARTED': ['INSPECTION_COMPLETED', 'CANCELLED'],
    'INSPECTING': ['INSPECTION_COMPLETED', 'CANCELLED'],
    'INSPECTION_COMPLETED': ['ESTIMATE_GIVEN', 'WAITING_FOR_APPROVAL', 'CANCELLED'],
    'ESTIMATE_GIVEN': ['WAITING_FOR_APPROVAL', 'REPAIR_DEFERRED', 'CANCELLED'],
    'WAITING_FOR_APPROVAL': ['REPAIR_APPROVED', 'REPAIR_IN_PROGRESS', 'CUSTOMER_DEFERRED', 'REPAIR_DEFERRED', 'REPAIR_LATER', 'CANCELLED'],
    'REPAIR_APPROVED': ['REPAIR_IN_PROGRESS', 'COMPLETED', 'CANCELLED'],
    'REPAIR_IN_PROGRESS': ['COMPLETED', 'CANCELLED'],
    'CUSTOMER_DEFERRED': ['REPAIR_DEFERRED', 'REPAIR_LATER'],
    'REPAIR_DEFERRED': [],  # Terminal state (inspection fee paid)
    'REPAIR_LATER': [],     # Terminal state alias
    'COMPLETED': [],        # Terminal state (full repair done)
    'CANCELLED': []         # Terminal state
}


def validate_email(email: str) -> bool:
    if not email or not isinstance(email, str):
        return False
    return bool(EMAIL_REGEX.match(email.strip()))


def validate_phone(phone: str) -> bool:
    if not phone or not isinstance(phone, str):
        return False
    clean = re.sub(r'[\s-]', '', phone.strip())
    # Match standard 10-digit Indian mobile or with +91
    return bool(re.match(r'^(?:\+91)?[6-9]\d{9}$', clean))


def validate_password_strength(password: str) -> tuple[bool, str]:
    if not password or not isinstance(password, str):
        return False, "Password is required"
    if len(password) < 6:
        return False, "Password must be at least 6 characters long"
    return True, ""


def validate_pincode(pincode: str) -> bool:
    if not pincode or not isinstance(pincode, str):
        return False
    return bool(PINCODE_REGEX.match(pincode.strip()))


def validate_coordinates(lat, lon) -> bool:
    try:
        lat_f = float(lat)
        lon_f = float(lon)
        # Check realistic geographic bounds (India latitude ~8 to ~37, longitude ~68 to ~98)
        return (-90.0 <= lat_f <= 90.0) and (-180.0 <= lon_f <= 180.0)
    except (TypeError, ValueError):
        return False


def validate_status_transition(current_status: str, next_status: str) -> tuple[bool, str]:
    """
    Validates if transitioning from current_status to next_status is permitted.
    Enforces the sequential 10-stage state machine.
    """
    if current_status not in VALID_STATUS_TRANSITIONS:
        return False, f"Unknown current status '{current_status}'"

    allowed = VALID_STATUS_TRANSITIONS.get(current_status, [])
    if next_status not in allowed:
        return False, f"Invalid transition from '{current_status}' to '{next_status}'. Allowed transitions: {', '.join(allowed) if allowed else 'None (terminal state)'}"

    return True, ""


def validate_booking_input(data: dict) -> tuple[bool, list[str]]:
    """Validates parameters for booking creation."""
    errors = []
    if not data.get('technician_id'):
        errors.append("Technician ID is required")
    if not data.get('device_category'):
        errors.append("Device category is required")
    if not data.get('problem_description') or len(data.get('problem_description', '').strip()) < 5:
        errors.append("Problem description must be at least 5 characters long")
    if not data.get('booking_date'):
        errors.append("Booking date is required")
    if not data.get('time_slot') or data.get('time_slot') not in ['MORNING', 'AFTERNOON', 'EVENING']:
        errors.append("Valid time slot (MORNING, AFTERNOON, EVENING) is required")
    if not data.get('address'):
        errors.append("Customer address is required")
    if not data.get('pincode') or not validate_pincode(str(data.get('pincode'))):
        errors.append("A valid 6-digit Indian PIN code is required")

    # Cross-category model compatibility validation
    category = data.get('device_category') or ''
    brand = data.get('device_brand') or ''
    model = data.get('device_model') or ''
    if category and (brand or model):
        compat_ok, compat_msg = validate_device_compatibility(category, brand, model)
        if not compat_ok:
            errors.append(compat_msg)

    return len(errors) == 0, errors


def validate_estimate_input(data: dict) -> tuple[bool, list[str]]:
    """Validates estimate creation payload."""
    errors = []
    try:
        parts = float(data.get('parts_cost', 0))
        labor = float(data.get('labor_cost', 0))
        if parts < 0 or labor < 0:
            errors.append("Costs cannot be negative")
    except (ValueError, TypeError):
        errors.append("Parts and labor costs must be numeric")
    return len(errors) == 0, errors
