"""
FIXCONNECT - Fleet Maintenance REST Blueprint (/api/fleet-maintenance)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.fleet_maintenance.service import FleetMaintenanceService
from backend.domains.fleet_maintenance.validators import FleetError
from backend.middleware.auth_middleware import login_required
from backend.utils.response import api_error, api_success

fleet_maintenance_bp = Blueprint(
    'fleet_maintenance',
    __name__,
    url_prefix='/api/fleet-maintenance',
)


def _handle_flt_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except FleetError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@fleet_maintenance_bp.route('/overview', methods=['GET'])
@login_required
@_handle_flt_errors
def get_overview():
    return api_success(data=FleetMaintenanceService.get_overview())


@fleet_maintenance_bp.route('/vehicles', methods=['POST'])
@login_required
@_handle_flt_errors
def register_vehicle():
    payload = request.get_json(silent=True) or {}
    res = FleetMaintenanceService.register_vehicle(payload, as_of_iso=payload.get('as_of_date'))
    return api_success(data=res, message=f"Vehicle {res['vehicle_reg']} registered", status_code=201)


@fleet_maintenance_bp.route('/vehicles/<int:vehicle_id>/service', methods=['POST'])
@login_required
@_handle_flt_errors
def log_service(vehicle_id):
    payload = request.get_json(silent=True) or {}
    res = FleetMaintenanceService.log_service(
        vehicle_id=vehicle_id,
        service_type=payload.get('service_type', 'PERIODIC'),
        odometer_km=int(payload.get('odometer_km', 0)),
        cost_inr=float(payload.get('cost_inr', 0.0)),
    )
    return api_success(data=res, message="Service log recorded", status_code=201)


@fleet_maintenance_bp.route('/vehicles/<int:vehicle_id>/ev-charge', methods=['POST'])
@login_required
@_handle_flt_errors
def log_ev_charge(vehicle_id):
    payload = request.get_json(silent=True) or {}
    res = FleetMaintenanceService.log_ev_charge(vehicle_id=vehicle_id, kwh_consumed=float(payload.get('kwh_consumed', 0.0)))
    return api_success(data=res, message="EV charging session logged", status_code=201)
