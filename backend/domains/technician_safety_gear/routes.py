"""
FIXCONNECT - Technician Safety Gear REST Blueprint (/api/safety-gear)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.technician_safety_gear.service import TechnicianSafetyGearService
from backend.domains.technician_safety_gear.validators import SafetyGearError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

technician_safety_gear_bp = Blueprint(
    'technician_safety_gear',
    __name__,
    url_prefix='/api/safety-gear',
)


def _handle_tsg_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except SafetyGearError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@technician_safety_gear_bp.route('/overview', methods=['GET'])
@login_required
@_handle_tsg_errors
def get_overview():
    return api_success(data=TechnicianSafetyGearService.get_overview())


@technician_safety_gear_bp.route('/kits', methods=['POST'])
@admin_required
@_handle_tsg_errors
def issue_kit():
    payload = request.get_json(silent=True) or {}
    res = TechnicianSafetyGearService.issue_kit(payload)
    return api_success(data=res, message=f"PPE Kit {res['kit_ref']} issued", status_code=201)


@technician_safety_gear_bp.route('/kits/<int:kit_id>/inspect', methods=['POST'])
@login_required
@_handle_tsg_errors
def inspect_kit(kit_id):
    payload = request.get_json(silent=True) or {}
    res = TechnicianSafetyGearService.record_inspection(
        kit_id=kit_id,
        gloves_intact=bool(payload.get('gloves_intact', False)),
        boots_compliant=bool(payload.get('boots_compliant', False)),
        tester_reading_ok=bool(payload.get('tester_reading_ok', False)),
    )
    return api_success(data=res, message="PPE safety inspection logged", status_code=201)


@technician_safety_gear_bp.route('/kits/<int:kit_id>/calibrate', methods=['POST'])
@admin_required
@_handle_tsg_errors
def calibrate_kit(kit_id):
    payload = request.get_json(silent=True) or {}
    res = TechnicianSafetyGearService.recalibrate_tool(
        kit_id=kit_id,
        lab_name=payload.get('lab_name', 'NABL Metrology Lab'),
        new_expiry_date=payload.get('new_expiry_date', ''),
    )
    return api_success(data=res, message="Tool recalibration logged and lockout cleared", status_code=201)
