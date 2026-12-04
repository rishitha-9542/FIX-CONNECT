"""
FIXCONNECT - Serialized Spare-Part Custody REST Blueprint (/api/parts-serial)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import admin_required, roles_required
from backend.utils.response import api_error, api_success
from backend.domains.parts_serialization.service import PartsSerializationService
from backend.domains.parts_serialization.validators import PartsSerializationError

parts_serial_bp = Blueprint('parts_serial', __name__, url_prefix='/api/parts-serial')


def _handle_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except PartsSerializationError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@parts_serial_bp.route('/units/mint', methods=['POST'])
@admin_required
@_handle_errors
def mint_units():
    units = PartsSerializationService.mint_serialized_batch(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data={'units': units, 'count': len(units)}, message=f"Minted {len(units)} GS1 units", status_code=201)


@parts_serial_bp.route('/units', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def list_units():
    actor = g.current_user
    actor_role = (actor.role or '').lower()
    tech_id = request.args.get('technician_id', type=int) if actor_role == 'admin' else actor.id
    rows = PartsSerializationService.list_units(
        technician_id=tech_id,
        status=request.args.get('status'),
        sku=request.args.get('sku'),
    )
    return api_success(data={'units': rows, 'count': len(rows)})


@parts_serial_bp.route('/units/<string:serial_or_id>/trace', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def trace_unit(serial_or_id: str):
    data = PartsSerializationService.get_unit_trace(serial_or_id)
    actor = g.current_user
    if (actor.role or '').lower() != 'admin':
        assigned = data['unit'].get('assigned_technician_id')
        if assigned != actor.id:
            return api_error("Forbidden: unit custody belongs to another depot/technician", status_code=403)
    return api_success(data=data)


@parts_serial_bp.route('/units/<int:unit_id>/scan-verify', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def scan_verify(unit_id: int):
    payload = request.get_json(silent=True) or {}
    res = PartsSerializationService.verify_scan(
        unit_id,
        scanned_raw_string=str(payload.get('scanned_raw_string') or ''),
        actor_user_id=g.current_user.id,
    )
    return api_success(data=res)


@parts_serial_bp.route('/units/<int:unit_id>/issue-van', methods=['POST'])
@admin_required
@_handle_errors
def issue_van(unit_id: int):
    res = PartsSerializationService.issue_to_van(
        unit_id,
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=res, message="Serialized part issued to mobile van trunk")


@parts_serial_bp.route('/units/<int:unit_id>/consume', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def consume_unit(unit_id: int):
    unit = PartsSerializationService.consume_on_booking(
        unit_id,
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
        actor_role=(g.current_user.role or '').lower(),
    )
    return api_success(data=unit, message="Part consumed and linked to booking warranty")


@parts_serial_bp.route('/units/<int:unit_id>/quarantine', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def quarantine_unit(unit_id: int):
    res = PartsSerializationService.quarantine_unit(
        unit_id,
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
        actor_role=(g.current_user.role or '').lower(),
    )
    return api_success(data=res, message="Part placed under quarantine hold", status_code=201)


@parts_serial_bp.route('/quarantine/<int:hold_id>/resolve', methods=['POST'])
@admin_required
@_handle_errors
def resolve_quarantine(hold_id: int):
    res = PartsSerializationService.resolve_quarantine(
        hold_id,
        request.get_json(silent=True) or {},
        admin_user_id=g.current_user.id,
    )
    return api_success(data=res, message="Quarantine disposition finalized")
