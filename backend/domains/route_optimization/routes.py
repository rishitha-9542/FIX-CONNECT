"""
FIXCONNECT - Route Optimization & VRP Wave Planner REST Blueprint (/api/route-optimization)
"""

from functools import wraps
from flask import Blueprint, Response, g, request

from backend.domains.route_optimization.service import RouteOptimizationService
from backend.domains.route_optimization.validators import RouteOptimizationError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

route_optimization_bp = Blueprint(
    'route_optimization',
    __name__,
    url_prefix='/api/route-optimization',
)


def _handle_ro_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except RouteOptimizationError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@route_optimization_bp.route('/overview', methods=['GET'])
@admin_required
@_handle_ro_errors
def get_overview():
    return api_success(data=RouteOptimizationService.get_dispatch_overview())


@route_optimization_bp.route('/waves', methods=['GET'])
@login_required
@_handle_ro_errors
def list_waves():
    rows = RouteOptimizationService.list_waves(status=request.args.get('status'))
    return api_success(data={'waves': rows, 'total': len(rows)})


@route_optimization_bp.route('/waves', methods=['POST'])
@admin_required
@_handle_ro_errors
def create_wave():
    payload = request.get_json(silent=True) or {}
    res = RouteOptimizationService.create_wave(payload, user_id=g.current_user.id)
    return api_success(data=res, message=f"Wave {res['wave_code']} created", status_code=201)


@route_optimization_bp.route('/waves/<int:wave_id>/stops', methods=['POST'])
@admin_required
@_handle_ro_errors
def add_wave_stop(wave_id):
    payload = request.get_json(silent=True) or {}
    res = RouteOptimizationService.add_stop_and_optimize(wave_id, payload)
    return api_success(data=res, message="Stop added and VRP route re-optimized", status_code=201)


@route_optimization_bp.route('/waves/<int:wave_id>/optimize', methods=['POST'])
@admin_required
@_handle_ro_errors
def optimize_wave(wave_id):
    res = RouteOptimizationService.optimize_wave(wave_id)
    return api_success(data=res, message="Wave solved cleanly via nearest-neighbor + 2-opt")


@route_optimization_bp.route('/stops/<int:stop_id>/status', methods=['PATCH'])
@login_required
@_handle_ro_errors
def update_stop_status(stop_id):
    payload = request.get_json(silent=True) or {}
    res = RouteOptimizationService.update_stop_status(stop_id, payload.get('status'))
    return api_success(data=res, message="Stop status updated")


@route_optimization_bp.route('/waves/<int:wave_id>/emergency-insert', methods=['POST'])
@admin_required
@_handle_ro_errors
def emergency_insert(wave_id):
    payload = request.get_json(silent=True) or {}
    res = RouteOptimizationService.propose_emergency_insertion(wave_id, payload)
    return api_success(data=res, message="Emergency slot insertion evaluated", status_code=201)


@route_optimization_bp.route('/waves/<int:wave_id>/mileage-claims', methods=['POST'])
@login_required
@_handle_ro_errors
def submit_mileage_claim(wave_id):
    payload = request.get_json(silent=True) or {}
    user = g.current_user
    if user.role == 'TECHNICIAN' and user.technician_profile:
        payload['technician_id'] = user.technician_profile.id
    res = RouteOptimizationService.submit_mileage_claim(wave_id, payload)
    return api_success(data=res, message="Mileage claim submitted", status_code=201)


@route_optimization_bp.route('/mileage-claims/<int:claim_id>/decision', methods=['POST'])
@admin_required
@_handle_ro_errors
def decide_mileage_claim(claim_id):
    payload = request.get_json(silent=True) or {}
    res = RouteOptimizationService.decide_mileage_claim(
        claim_id,
        payload.get('decision'),
        payload.get('reviewer_note', ''),
    )
    return api_success(data=res, message="Mileage claim decision saved")


@route_optimization_bp.route('/export.csv', methods=['GET'])
@admin_required
@_handle_ro_errors
def export_waves_csv():
    csv_text = RouteOptimizationService.export_waves_csv()
    return Response(
        csv_text,
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename="fixconnect_dispatch_waves.csv"'},
    )
