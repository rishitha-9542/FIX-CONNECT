"""
FIXCONNECT - Slot Surge Throttling REST Blueprint (/api/slot-throttling)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.slot_surge_throttling.service import SlotSurgeThrottlingService
from backend.domains.slot_surge_throttling.validators import SlotThrottleError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

slot_surge_throttling_bp = Blueprint(
    'slot_surge_throttling',
    __name__,
    url_prefix='/api/slot-throttling',
)


def _handle_sst_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except SlotThrottleError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@slot_surge_throttling_bp.route('/overview', methods=['GET'])
@login_required
@_handle_sst_errors
def get_overview():
    return api_success(data=SlotSurgeThrottlingService.get_overview())


@slot_surge_throttling_bp.route('/gates', methods=['POST'])
@admin_required
@_handle_sst_errors
def create_gate():
    payload = request.get_json(silent=True) or {}
    res = SlotSurgeThrottlingService.create_gate(
        hub_code=payload.get('hub_code', ''),
        slot_window=payload.get('slot_window', ''),
        max_bookings=int(payload.get('max_bookings', 10)),
        booked_count=int(payload.get('booked_count', 0)),
    )
    return api_success(data=res, message=f"Gate {res['gate_ref']} configured", status_code=201)


@slot_surge_throttling_bp.route('/admit', methods=['POST'])
@login_required
@_handle_sst_errors
def admit_or_waitlist():
    payload = request.get_json(silent=True) or {}
    res = SlotSurgeThrottlingService.admit_or_waitlist(
        gate_id=int(payload.get('gate_id', 0)),
        user_id=int(payload.get('user_id') or g.current_user.id),
        booking_ref=payload.get('booking_ref', ''),
    )
    msg = 'Admitted to slot' if res['admitted'] else 'Waitlisted with voluntary reschedule voucher'
    return api_success(data=res, message=msg, status_code=201)
