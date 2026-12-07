"""
FIXCONNECT - Incentives & Payroll REST Blueprint (/api/incentives-payroll)
"""

from functools import wraps
from flask import Blueprint, Response, g, request

from backend.middleware.auth_middleware import admin_required, roles_required
from backend.utils.response import api_error, api_success
from backend.domains.incentives_payroll.service import PayrollService
from backend.domains.incentives_payroll.validators import PayrollError

incentives_payroll_bp = Blueprint(
    'incentives_payroll',
    __name__,
    url_prefix='/api/incentives-payroll',
)


def _handle_payroll_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except PayrollError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@incentives_payroll_bp.route('/tiers/sync', methods=['POST'])
@admin_required
@_handle_payroll_errors
def sync_tiers():
    tiers = PayrollService.sync_default_tiers()
    return api_success(data={'tiers': tiers, 'count': len(tiers)}, message="Canonical incentive tiers synchronized")


@incentives_payroll_bp.route('/tiers', methods=['POST'])
@admin_required
@_handle_payroll_errors
def upsert_tier():
    tier = PayrollService.upsert_tier(request.get_json(silent=True) or {})
    return api_success(data=tier, message=f"Incentive tier {tier['tier_code']} saved", status_code=201)


@incentives_payroll_bp.route('/tiers', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_payroll_errors
def list_tiers():
    is_admin = (g.current_user.role or '').upper() == 'ADMIN'
    active_only = not (is_admin and request.args.get('all') == '1')
    tiers = PayrollService.list_tiers(active_only=active_only)
    return api_success(data={'tiers': tiers, 'count': len(tiers)})


@incentives_payroll_bp.route('/adjustments', methods=['POST'])
@admin_required
@_handle_payroll_errors
def create_adjustment():
    entry = PayrollService.record_adjustment(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=entry, message=f"Adjustment {entry['entry_ref']} recorded", status_code=201)


@incentives_payroll_bp.route('/adjustments', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_payroll_errors
def list_adjustments():
    rows = PayrollService.list_adjustments(
        actor_user_id=g.current_user.id,
        actor_role=g.current_user.role,
        technician_id=request.args.get('technician_id', type=int),
        pay_month=request.args.get('pay_month'),
        entry_type=request.args.get('entry_type'),
    )
    return api_success(data={'adjustments': rows, 'count': len(rows)})


@incentives_payroll_bp.route('/slips/preview', methods=['POST'])
@admin_required
@_handle_payroll_errors
def preview_slip():
    preview = PayrollService.preview_payout(request.get_json(silent=True) or {})
    return api_success(data=preview, message="Payout calculation preview ready")


@incentives_payroll_bp.route('/slips/generate', methods=['POST'])
@admin_required
@_handle_payroll_errors
def generate_slip():
    slip = PayrollService.generate_payout_slip(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=slip, message=f"Payout slip {slip['slip_number']} generated", status_code=201)


@incentives_payroll_bp.route('/slips', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_payroll_errors
def list_slips():
    rows = PayrollService.list_slips(
        actor_user_id=g.current_user.id,
        actor_role=g.current_user.role,
        technician_id=request.args.get('technician_id', type=int),
        pay_month=request.args.get('pay_month'),
        status=request.args.get('status'),
    )
    return api_success(data={'slips': rows, 'count': len(rows)})


@incentives_payroll_bp.route('/slips/<int:slip_id>', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_payroll_errors
def get_slip(slip_id: int):
    slip = PayrollService.get_slip(
        slip_id=slip_id,
        actor_user_id=g.current_user.id,
        actor_role=g.current_user.role,
    )
    return api_success(data=slip)


@incentives_payroll_bp.route('/slips/<int:slip_id>/transition', methods=['POST'])
@admin_required
@_handle_payroll_errors
def transition_slip(slip_id: int):
    payload = request.get_json(silent=True) or {}
    slip = PayrollService.transition_slip(
        slip_id=slip_id,
        next_status=payload.get('status'),
        utr_reference=payload.get('utr_reference'),
        actor_user_id=g.current_user.id,
    )
    return api_success(data=slip, message=f"Payout slip moved to {slip['status']}")


@incentives_payroll_bp.route('/summary', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_payroll_errors
def payroll_summary():
    summary = PayrollService.get_summary(
        actor_user_id=g.current_user.id,
        actor_role=g.current_user.role,
        pay_month=request.args.get('pay_month'),
        technician_id=request.args.get('technician_id', type=int),
    )
    return api_success(data=summary)


@incentives_payroll_bp.route('/slips.csv', methods=['GET'])
@admin_required
@_handle_payroll_errors
def export_slips_csv():
    csv_text = PayrollService.export_csv(pay_month=request.args.get('pay_month'))
    return Response(
        csv_text,
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename="monthly_payout_slips.csv"'},
    )
