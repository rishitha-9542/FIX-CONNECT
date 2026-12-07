"""
FIXCONNECT - Customer Preferences REST Blueprint (/api/customer-prefs)
Strictly protected by @roles_required('CUSTOMER', 'ADMIN') and per-record IDOR checks.
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import roles_required
from backend.utils.response import api_error, api_success
from backend.domains.customer_prefs.service import CustomerPrefsService
from backend.domains.customer_prefs.validators import CustomerPrefsError

customer_prefs_bp = Blueprint(
    'customer_prefs',
    __name__,
    url_prefix='/api/customer-prefs',
)


def _handle_prefs_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except CustomerPrefsError as exc:
            return api_error(exc.message, errors=exc.errors, status_code=exc.status_code)
    return wrapper


def _parse_optional_int_arg(name: str) -> int | None:
    raw = request.args.get(name)
    if raw is None or raw.strip() == '':
        return None
    try:
        return int(raw)
    except ValueError:
        raise CustomerPrefsError(f"Query parameter '{name}' must be an integer.", status_code=400)


# ----------------------------------------------------------------------
# Municipal Zone Preview
# ----------------------------------------------------------------------
@customer_prefs_bp.route('/zone-check', methods=['GET'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def check_pincode_zone():
    pincode = request.args.get('pincode', '')
    result = CustomerPrefsService.check_pincode_zone(pincode)
    return api_success(data=result)


# ----------------------------------------------------------------------
# Saved Addresses
# ----------------------------------------------------------------------
@customer_prefs_bp.route('/addresses', methods=['GET'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def list_addresses():
    customer_id = _parse_optional_int_arg('customer_id')
    include_inactive = request.args.get('include_inactive', 'false').lower() == 'true'
    zone_filter = request.args.get('zone')
    rows = CustomerPrefsService.list_addresses(
        g.current_user,
        customer_id=customer_id,
        include_inactive=include_inactive,
        zone_filter=zone_filter,
    )
    return api_success(data={'addresses': rows, 'count': len(rows)})


@customer_prefs_bp.route('/addresses', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def create_address():
    payload = request.get_json(silent=True)
    if payload is None:
        return api_error("Valid JSON payload required.", status_code=400)
    created = CustomerPrefsService.create_address(g.current_user, payload)
    return api_success(data=created, message="Saved address added", status_code=201)


@customer_prefs_bp.route('/addresses/<int:address_id>', methods=['GET'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def get_address(address_id: int):
    addr = CustomerPrefsService.get_address(address_id, g.current_user)
    return api_success(data=addr)


@customer_prefs_bp.route('/addresses/<int:address_id>', methods=['PUT'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def update_address(address_id: int):
    payload = request.get_json(silent=True)
    if payload is None:
        return api_error("Valid JSON payload required.", status_code=400)
    updated = CustomerPrefsService.update_address(address_id, g.current_user, payload)
    return api_success(data=updated, message="Saved address updated")


@customer_prefs_bp.route('/addresses/<int:address_id>/set-default', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def set_default_address(address_id: int):
    updated = CustomerPrefsService.set_default_address(address_id, g.current_user)
    return api_success(data=updated, message="Default address updated")


@customer_prefs_bp.route('/addresses/<int:address_id>', methods=['DELETE'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def delete_address(address_id: int):
    res = CustomerPrefsService.deactivate_address(address_id, g.current_user)
    return api_success(data=res, message="Saved address deactivated")


# ----------------------------------------------------------------------
# Household Delegates
# ----------------------------------------------------------------------
@customer_prefs_bp.route('/delegates', methods=['GET'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def list_delegates():
    customer_id = _parse_optional_int_arg('customer_id')
    include_inactive = request.args.get('include_inactive', 'false').lower() == 'true'
    res = CustomerPrefsService.list_delegates(
        g.current_user,
        customer_id=customer_id,
        include_inactive=include_inactive,
    )
    return api_success(data=res)


@customer_prefs_bp.route('/delegates', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def create_delegate():
    payload = request.get_json(silent=True)
    if payload is None:
        return api_error("Valid JSON payload required.", status_code=400)
    created = CustomerPrefsService.create_delegate(g.current_user, payload)
    return api_success(data=created, message="Household delegate added", status_code=201)


@customer_prefs_bp.route('/delegates/<int:delegate_id>', methods=['GET'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def get_delegate(delegate_id: int):
    row = CustomerPrefsService.get_delegate(delegate_id, g.current_user)
    return api_success(data=row)


@customer_prefs_bp.route('/delegates/<int:delegate_id>', methods=['PUT'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def update_delegate(delegate_id: int):
    payload = request.get_json(silent=True)
    if payload is None:
        return api_error("Valid JSON payload required.", status_code=400)
    updated = CustomerPrefsService.update_delegate(delegate_id, g.current_user, payload)
    return api_success(data=updated, message="Household delegate updated")


@customer_prefs_bp.route('/delegates/<int:delegate_id>/verify-otp', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def verify_delegate_otp(delegate_id: int):
    payload = request.get_json(silent=True) or {}
    updated = CustomerPrefsService.verify_delegate_otp(
        delegate_id,
        g.current_user,
        payload.get('otp_code', ''),
    )
    return api_success(data=updated, message="Delegate OTP verification completed")


@customer_prefs_bp.route('/delegates/<int:delegate_id>/evaluate-approval', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def evaluate_delegate_approval(delegate_id: int):
    payload = request.get_json(silent=True) or {}
    res = CustomerPrefsService.evaluate_delegate_approval(
        delegate_id,
        g.current_user,
        payload.get('estimate_amount_inr'),
    )
    return api_success(data=res)


@customer_prefs_bp.route('/delegates/<int:delegate_id>', methods=['DELETE'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def delete_delegate(delegate_id: int):
    res = CustomerPrefsService.deactivate_delegate(delegate_id, g.current_user)
    return api_success(data=res, message="Household delegate deactivated")


# ----------------------------------------------------------------------
# Booking Preference Templates
# ----------------------------------------------------------------------
@customer_prefs_bp.route('/templates', methods=['GET'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def list_templates():
    customer_id = _parse_optional_int_arg('customer_id')
    rows = CustomerPrefsService.list_templates(g.current_user, customer_id=customer_id)
    return api_success(data={'templates': rows, 'count': len(rows)})


@customer_prefs_bp.route('/templates', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def create_template():
    payload = request.get_json(silent=True)
    if payload is None:
        return api_error("Valid JSON payload required.", status_code=400)
    created = CustomerPrefsService.create_template(g.current_user, payload)
    return api_success(data=created, message="Booking preference template created", status_code=201)


@customer_prefs_bp.route('/templates/<int:template_id>', methods=['GET'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def get_template(template_id: int):
    row = CustomerPrefsService.get_template(template_id, g.current_user)
    return api_success(data=row)


@customer_prefs_bp.route('/templates/<int:template_id>', methods=['PUT'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def update_template(template_id: int):
    payload = request.get_json(silent=True)
    if payload is None:
        return api_error("Valid JSON payload required.", status_code=400)
    updated = CustomerPrefsService.update_template(template_id, g.current_user, payload)
    return api_success(data=updated, message="Booking preference template updated")


@customer_prefs_bp.route('/templates/<int:template_id>', methods=['DELETE'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def delete_template(template_id: int):
    removed = CustomerPrefsService.delete_template(template_id, g.current_user)
    return api_success(data=removed, message="Booking preference template deleted")


# ----------------------------------------------------------------------
# Combined Booking Prefill Summary
# ----------------------------------------------------------------------
@customer_prefs_bp.route('/prefill-summary', methods=['GET'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_prefs_errors
def prefill_summary():
    customer_id = _parse_optional_int_arg('customer_id')
    template_id = _parse_optional_int_arg('template_id')
    summary = CustomerPrefsService.get_prefill_summary(
        g.current_user,
        customer_id=customer_id,
        template_id=template_id,
    )
    return api_success(data=summary)
