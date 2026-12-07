"""
FIXCONNECT - Dispatch SLA Heatmap REST Blueprint (/api/sla-heatmap)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.dispatch_sla_heatmap.service import DispatchSlaHeatmapService
from backend.domains.dispatch_sla_heatmap.validators import DispatchHeatmapError
from backend.middleware.auth_middleware import admin_required, login_required, roles_required
from backend.utils.response import api_error, api_success

dispatch_sla_heatmap_bp = Blueprint(
    'dispatch_sla_heatmap',
    __name__,
    url_prefix='/api/sla-heatmap',
)


def _handle_dsh_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except DispatchHeatmapError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@dispatch_sla_heatmap_bp.route('/overview', methods=['GET'])
@login_required
@_handle_dsh_errors
def get_overview():
    return api_success(data=DispatchSlaHeatmapService.get_overview())


@dispatch_sla_heatmap_bp.route('/samples', methods=['POST'])
@roles_required('ADMIN', 'TECHNICIAN')
@_handle_dsh_errors
def record_sample():
    payload = request.get_json(silent=True) or {}
    res = DispatchSlaHeatmapService.record_sample(
        pincode=payload.get('pincode', ''),
        hour_slot=payload.get('hour_slot', ''),
        booking_ref=payload.get('booking_ref', ''),
        dispatch_mins=float(payload.get('dispatch_mins', 0.0)),
        sla_target_mins=float(payload.get('sla_target_mins', 20.0)),
    )
    return api_success(data=res, message='Latency sample recorded', status_code=201)


@dispatch_sla_heatmap_bp.route('/reallocations', methods=['POST'])
@admin_required
@_handle_dsh_errors
def create_reallocation():
    payload = request.get_json(silent=True) or {}
    res = DispatchSlaHeatmapService.reallocate_shift(
        alert_id=int(payload.get('alert_id', 0)),
        from_pincode=payload.get('from_pincode', ''),
        tech_count=int(payload.get('tech_count', 2)),
    )
    return api_success(data=res, message='Shift reallocation dispatched', status_code=201)
