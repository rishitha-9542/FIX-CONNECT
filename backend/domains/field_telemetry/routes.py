"""
FIXCONNECT - Field Telemetry, Geo-Fence Check-In & Safety Checklists REST Blueprint (/api/field-telemetry)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import (
    admin_required,
    login_required,
    roles_required,
    technician_required,
)
from backend.utils.response import api_error, api_success
from backend.domains.field_telemetry.service import FieldTelemetryService
from backend.domains.field_telemetry.validators import FieldTelemetryError

field_telemetry_bp = Blueprint(
    'field_telemetry',
    __name__,
    url_prefix='/api/field-telemetry',
)


def _handle_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except FieldTelemetryError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


# ----------------------------------------------------------------------
# Geo-Fence Zone Endpoints
# ----------------------------------------------------------------------

@field_telemetry_bp.route('/zones', methods=['POST'])
@admin_required
@_handle_errors
def create_zone():
    zone = FieldTelemetryService.create_zone(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=zone, message="Geo-fence zone created", status_code=201)


@field_telemetry_bp.route('/zones', methods=['GET'])
@login_required
@_handle_errors
def list_zones():
    rows = FieldTelemetryService.list_zones(
        city=request.args.get('city'),
        active=request.args.get('active'),
    )
    return api_success(data={'zones': rows, 'count': len(rows)})


@field_telemetry_bp.route('/zones/<int:zone_id>', methods=['GET'])
@login_required
@_handle_errors
def get_zone(zone_id: int):
    zone = FieldTelemetryService.get_zone(zone_id)
    return api_success(data=zone)


@field_telemetry_bp.route('/zones/<int:zone_id>', methods=['PUT'])
@admin_required
@_handle_errors
def update_zone(zone_id: int):
    zone = FieldTelemetryService.update_zone(
        zone_id,
        request.get_json(silent=True) or {},
    )
    return api_success(data=zone, message="Geo-fence zone updated")


@field_telemetry_bp.route('/zones/<int:zone_id>/toggle', methods=['POST'])
@admin_required
@_handle_errors
def toggle_zone(zone_id: int):
    payload = request.get_json(silent=True) or {}
    active = payload.get('active') if 'active' in payload else None
    zone = FieldTelemetryService.toggle_zone(zone_id, active=active)
    state_label = 'activated' if zone['active'] else 'deactivated'
    return api_success(data=zone, message=f"Geo-fence zone {state_label}")


# ----------------------------------------------------------------------
# Technician Check-In Ping & Live Booking Telemetry Endpoints
# ----------------------------------------------------------------------

@field_telemetry_bp.route('/checkin/ping', methods=['POST'])
@technician_required
@_handle_errors
def record_checkin_ping():
    result = FieldTelemetryService.record_checkin_ping(
        request.get_json(silent=True) or {},
        technician_user=g.current_user,
    )
    return api_success(
        data=result,
        message="Technician telemetry ping recorded",
        status_code=201,
    )


@field_telemetry_bp.route('/bookings/<string:booking_id>/live', methods=['GET'])
@login_required
@_handle_errors
def get_booking_live_telemetry(booking_id: str):
    telemetry = FieldTelemetryService.get_booking_live_telemetry(
        booking_id,
        actor_user=g.current_user,
    )
    return api_success(data=telemetry)


@field_telemetry_bp.route('/bookings/<string:booking_id>/eta-recompute', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def recompute_booking_eta(booking_id: str):
    forecast = FieldTelemetryService.recompute_booking_eta(
        booking_id,
        request.get_json(silent=True) or {},
        actor_user=g.current_user,
    )
    return api_success(
        data=forecast,
        message="ETA drift forecast recomputed",
        status_code=201,
    )


@field_telemetry_bp.route('/bookings/<string:booking_id>/eta-history', methods=['GET'])
@login_required
@_handle_errors
def get_booking_eta_history(booking_id: str):
    rows = FieldTelemetryService.get_booking_eta_history(
        booking_id,
        actor_user=g.current_user,
    )
    return api_success(data={'booking_id': booking_id, 'forecasts': rows, 'count': len(rows)})


# ----------------------------------------------------------------------
# Pre-Repair Safety Checklist & Audit Endpoints
# ----------------------------------------------------------------------

@field_telemetry_bp.route('/safety-checklists', methods=['POST'])
@technician_required
@_handle_errors
def submit_safety_checklist():
    checklist = FieldTelemetryService.submit_safety_checklist(
        request.get_json(silent=True) or {},
        technician_user=g.current_user,
    )
    msg = (
        "Pre-repair safety checklist passed"
        if checklist['passed']
        else "Safety hazard detected; repair blocked until remediated"
    )
    return api_success(data=checklist, message=msg, status_code=201)


@field_telemetry_bp.route('/safety-checklists', methods=['GET'])
@login_required
@_handle_errors
def list_safety_checklists():
    limit_raw = request.args.get('limit', '100')
    limit = int(limit_raw) if str(limit_raw).isdigit() else 100
    rows = FieldTelemetryService.list_safety_checklists(
        actor_user=g.current_user,
        booking_id=request.args.get('booking_id'),
        status=request.args.get('status'),
        passed=request.args.get('passed'),
        limit=limit,
    )
    return api_success(data={'checklists': rows, 'count': len(rows)})


@field_telemetry_bp.route('/safety-checklists/<int:checklist_id>', methods=['GET'])
@login_required
@_handle_errors
def get_safety_checklist(checklist_id: int):
    row = FieldTelemetryService.get_safety_checklist(
        checklist_id,
        actor_user=g.current_user,
    )
    return api_success(data=row)


@field_telemetry_bp.route('/safety-checklists/<int:checklist_id>/audit', methods=['POST'])
@admin_required
@_handle_errors
def audit_safety_checklist(checklist_id: int):
    row = FieldTelemetryService.audit_safety_checklist(
        checklist_id,
        request.get_json(silent=True) or {},
        auditor_user_id=g.current_user.id,
    )
    return api_success(data=row, message="Safety checklist audit recorded")


# ----------------------------------------------------------------------
# Operations SLA Summary & Technician Snapshot Endpoints
# ----------------------------------------------------------------------

@field_telemetry_bp.route('/ops/summary', methods=['GET'])
@admin_required
@_handle_errors
def ops_summary():
    summary = FieldTelemetryService.get_ops_summary(city=request.args.get('city'))
    return api_success(data=summary)


@field_telemetry_bp.route('/technician/my-telemetry', methods=['GET'])
@technician_required
@_handle_errors
def technician_my_telemetry():
    snapshot = FieldTelemetryService.get_technician_telemetry_snapshot(g.current_user.id)
    return api_success(data=snapshot)
