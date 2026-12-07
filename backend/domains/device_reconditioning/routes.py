"""
FIXCONNECT - Device Reconditioning REST Blueprint (/api/device-reconditioning)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.device_reconditioning.service import DeviceReconditioningService
from backend.domains.device_reconditioning.validators import ReconditioningError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

device_reconditioning_bp = Blueprint(
    'device_reconditioning',
    __name__,
    url_prefix='/api/device-reconditioning',
)


def _handle_drc_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ReconditioningError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@device_reconditioning_bp.route('/overview', methods=['GET'])
@login_required
@_handle_drc_errors
def get_overview():
    return api_success(data=DeviceReconditioningService.get_overview())


@device_reconditioning_bp.route('/intake', methods=['POST'])
@login_required
@_handle_drc_errors
def intake_unit():
    payload = request.get_json(silent=True) or {}
    res = DeviceReconditioningService.intake_unit(
        device_category=payload.get('device_category', ''),
        brand_model=payload.get('brand_model', ''),
        serial_number=payload.get('serial_number', ''),
        acquisition_cost_inr=float(payload.get('acquisition_cost_inr', 0.0)),
    )
    return api_success(data=res, message=f"Unit {res['unit_ref']} checked in", status_code=201)


@device_reconditioning_bp.route('/units/<int:unit_id>/work-order', methods=['POST'])
@login_required
@_handle_drc_errors
def record_work_order(unit_id):
    payload = request.get_json(silent=True) or {}
    res = DeviceReconditioningService.record_work_order(
        unit_id=unit_id,
        technician_id=int(payload.get('technician_id', 4)),
        parts_cost_inr=float(payload.get('parts_cost_inr', 0.0)),
        labor_cost_inr=float(payload.get('labor_cost_inr', 0.0)),
    )
    return api_success(data=res, message="Refurbish work order saved", status_code=201)


@device_reconditioning_bp.route('/units/<int:unit_id>/certify', methods=['POST'])
@admin_required
@_handle_drc_errors
def certify_unit(unit_id):
    payload = request.get_json(silent=True) or {}
    res = DeviceReconditioningService.certify_and_list(
        unit_id=unit_id,
        electrical_safety_ok=bool(payload.get('electrical_safety_ok', False)),
        cosmetic_score=int(payload.get('cosmetic_score', 0)),
        target_resale_price_inr=float(payload.get('target_resale_price_inr', 0.0)),
    )
    return api_success(data=res, message="QC grading finalized", status_code=201)
