"""
FIXCONNECT - Workforce Rostering, Leave & Shift Swap REST Blueprint (/api/workforce-rostering)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import admin_required, roles_required
from backend.utils.response import api_error, api_success
from backend.domains.workforce_rostering.service import WorkforceRosteringService
from backend.domains.workforce_rostering.validators import WorkforceRosteringError

workforce_rostering_bp = Blueprint(
    'workforce_rostering',
    __name__,
    url_prefix='/api/workforce-rostering',
)


def _handle_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except WorkforceRosteringError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@workforce_rostering_bp.route('/holidays', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def list_holidays():
    rows = WorkforceRosteringService.list_ap_holidays()
    return api_success(data={'holidays': rows, 'count': len(rows)})


@workforce_rostering_bp.route('/technicians', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def list_technicians():
    rows = WorkforceRosteringService.list_active_technicians()
    return api_success(data={'technicians': rows, 'count': len(rows)})


@workforce_rostering_bp.route('/coverage', methods=['GET'])
@admin_required
@_handle_errors
def zone_coverage():
    report = WorkforceRosteringService.get_zone_coverage_report(request.args.get('date'))
    return api_success(data=report)


@workforce_rostering_bp.route('/shifts', methods=['POST'])
@admin_required
@_handle_errors
def create_shift():
    shift = WorkforceRosteringService.create_shift_assignment(request.get_json(silent=True) or {})
    return api_success(
        data=shift,
        message=f"Shift {shift['shift_ref']} scheduled",
        status_code=201,
    )


@workforce_rostering_bp.route('/shifts', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def list_shifts():
    actor = g.current_user
    actor_role = (actor.role or '').upper()
    requested_tech_id = request.args.get('technician_id', type=int)

    if actor_role != 'ADMIN':
        if requested_tech_id is not None and requested_tech_id != actor.id:
            return api_error("Forbidden: technicians can only view their own shifts", status_code=403)
        tech_id = actor.id
    else:
        tech_id = requested_tech_id

    rows = WorkforceRosteringService.list_shifts(
        technician_id=tech_id,
        shift_date=request.args.get('date'),
        zone_code=request.args.get('zone_code'),
        status=request.args.get('status'),
    )
    return api_success(data={'shifts': rows, 'count': len(rows)})


@workforce_rostering_bp.route('/shifts/<int:shift_id>/check-in', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def check_in_shift(shift_id: int):
    shift = WorkforceRosteringService.check_in_shift(
        shift_id,
        actor_user_id=g.current_user.id,
        actor_role=(g.current_user.role or '').upper(),
    )
    return api_success(data=shift, message=f"Shift {shift['shift_ref']} checked in")


@workforce_rostering_bp.route('/shifts/<int:shift_id>/complete', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def complete_shift(shift_id: int):
    shift = WorkforceRosteringService.complete_shift(
        shift_id,
        actor_user_id=g.current_user.id,
        actor_role=(g.current_user.role or '').upper(),
    )
    return api_success(data=shift, message=f"Shift {shift['shift_ref']} completed")


@workforce_rostering_bp.route('/shifts/<int:shift_id>/cancel', methods=['POST'])
@admin_required
@_handle_errors
def cancel_shift(shift_id: int):
    shift = WorkforceRosteringService.cancel_shift(shift_id)
    return api_success(data=shift, message=f"Shift {shift['shift_ref']} cancelled")


@workforce_rostering_bp.route('/leave', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def submit_leave():
    payload = request.get_json(silent=True) or {}
    actor = g.current_user
    actor_role = (actor.role or '').upper()

    if actor_role != 'ADMIN':
        raw_tech_id = payload.get('technician_id')
        if raw_tech_id is not None and raw_tech_id != '':
            try:
                parsed_tech_id = int(raw_tech_id)
            except (TypeError, ValueError) as exc:
                raise WorkforceRosteringError("'technician_id' must be a valid integer") from exc
            if parsed_tech_id != actor.id:
                return api_error("Forbidden: technicians can only submit leave requests for themselves", status_code=403)
        tech_id = actor.id
    else:
        raw_tech_id = payload.get('technician_id')
        if raw_tech_id is not None and raw_tech_id != '':
            try:
                tech_id = int(raw_tech_id)
            except (TypeError, ValueError) as exc:
                raise WorkforceRosteringError("'technician_id' must be a valid integer") from exc
        else:
            tech_id = actor.id

    leave_req = WorkforceRosteringService.submit_leave_request(payload, technician_id=tech_id)
    return api_success(
        data=leave_req,
        message=f"Leave request {leave_req['request_ref']} submitted",
        status_code=201,
    )


@workforce_rostering_bp.route('/leave', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def list_leave():
    actor = g.current_user
    actor_role = (actor.role or '').upper()
    requested_tech_id = request.args.get('technician_id', type=int)

    if actor_role != 'ADMIN':
        if requested_tech_id is not None and requested_tech_id != actor.id:
            return api_error("Forbidden: technicians can only view their own leave requests", status_code=403)
        tech_id = actor.id
    else:
        tech_id = requested_tech_id

    rows = WorkforceRosteringService.list_leave_requests(
        technician_id=tech_id,
        status=request.args.get('status'),
        request_type=request.args.get('request_type'),
    )
    return api_success(data={'leave_requests': rows, 'count': len(rows)})


@workforce_rostering_bp.route('/leave/balance', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def leave_balance():
    actor = g.current_user
    actor_role = (actor.role or '').upper()
    requested_tech_id = request.args.get('technician_id', type=int)

    if actor_role != 'ADMIN':
        if requested_tech_id is not None and requested_tech_id != actor.id:
            return api_error("Forbidden: technicians can only view their own leave balance", status_code=403)
        tech_id = actor.id
    else:
        tech_id = requested_tech_id or actor.id

    balance = WorkforceRosteringService.get_leave_balance(tech_id)
    return api_success(data=balance)


@workforce_rostering_bp.route('/leave/<int:request_id>/review', methods=['POST'])
@admin_required
@_handle_errors
def review_leave(request_id: int):
    leave_req = WorkforceRosteringService.review_leave_request(
        request_id,
        request.get_json(silent=True) or {},
        admin_user_id=g.current_user.id,
    )
    return api_success(
        data=leave_req,
        message=f"Leave request {leave_req['request_ref']} {leave_req['status'].lower()}",
    )


@workforce_rostering_bp.route('/swaps', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def create_swap():
    swap = WorkforceRosteringService.create_swap_offer(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
        actor_role=(g.current_user.role or '').upper(),
    )
    return api_success(
        data=swap,
        message=f"Shift swap offer {swap['swap_ref']} created",
        status_code=201,
    )


@workforce_rostering_bp.route('/swaps', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def list_swaps():
    actor = g.current_user
    rows = WorkforceRosteringService.list_swaps(
        actor_user_id=actor.id,
        actor_role=(actor.role or '').upper(),
        status=request.args.get('status'),
    )
    return api_success(data={'swaps': rows, 'count': len(rows)})


@workforce_rostering_bp.route('/swaps/<int:swap_id>/peer-respond', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def peer_respond_swap(swap_id: int):
    swap = WorkforceRosteringService.peer_respond_swap(
        swap_id,
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(
        data=swap,
        message=f"Shift swap {swap['swap_ref']} updated ({swap['status']})",
    )


@workforce_rostering_bp.route('/swaps/<int:swap_id>/admin-review', methods=['POST'])
@admin_required
@_handle_errors
def admin_review_swap(swap_id: int):
    swap = WorkforceRosteringService.admin_review_swap(
        swap_id,
        request.get_json(silent=True) or {},
    )
    return api_success(
        data=swap,
        message=f"Shift swap {swap['swap_ref']} {swap['status'].lower()}",
    )
