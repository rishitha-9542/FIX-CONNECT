"""
FIXCONNECT - Holiday Capacity REST Blueprint (/api/holiday-capacity)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.holiday_capacity.service import HolidayCapacityService
from backend.domains.holiday_capacity.validators import HolidayCapacityError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

holiday_capacity_bp = Blueprint(
    'holiday_capacity',
    __name__,
    url_prefix='/api/holiday-capacity',
)


def _handle_hcap_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except HolidayCapacityError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@holiday_capacity_bp.route('/overview', methods=['GET'])
@login_required
@_handle_hcap_errors
def get_overview():
    return api_success(data=HolidayCapacityService.get_overview())


@holiday_capacity_bp.route('/events', methods=['POST'])
@admin_required
@_handle_hcap_errors
def create_event():
    payload = request.get_json(silent=True) or {}
    res = HolidayCapacityService.create_event(payload)
    return api_success(data=res, message=f"Event {res['event_code']} created", status_code=201)


@holiday_capacity_bp.route('/events/<int:event_id>/quotas', methods=['POST'])
@admin_required
@_handle_hcap_errors
def set_zone_quota(event_id):
    payload = request.get_json(silent=True) or {}
    res = HolidayCapacityService.set_zone_quota(
        event_id=event_id,
        zone_code=payload.get('zone_code', ''),
        max_bookings=int(payload.get('max_bookings', 10)),
        blackout_active=bool(payload.get('blackout_active', False)),
    )
    return api_success(data=res, message="Zone holiday quota saved", status_code=201)


@holiday_capacity_bp.route('/events/<int:event_id>/standby', methods=['POST'])
@login_required
@_handle_hcap_errors
def confirm_standby(event_id):
    payload = request.get_json(silent=True) or {}
    res = HolidayCapacityService.confirm_standby(
        event_id=event_id,
        technician_id=int(payload.get('technician_id', 0)),
        zone_code=payload.get('zone_code', ''),
        shift_window=payload.get('shift_window', '09:00-18:00'),
    )
    return api_success(data=res, message="Standby shift confirmed", status_code=201)


@holiday_capacity_bp.route('/quotas/<int:quota_id>/reserve', methods=['POST'])
@login_required
@_handle_hcap_errors
def reserve_slot(quota_id):
    payload = request.get_json(silent=True) or {}
    res = HolidayCapacityService.book_holiday_slot(quota_id=quota_id, booking_id=int(payload.get('booking_id', 0)))
    return api_success(data=res, message="Holiday booking slot reserved", status_code=201)
