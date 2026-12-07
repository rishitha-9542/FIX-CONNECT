"""
FIXCONNECT - Branch Operations REST Blueprint (/api/branches)
Exposes branch directory/nearest lookup, hub onboarding, capacity windows,
franchise royalty settlements, CSV export, escalations, and SLA scorecards.
"""

from functools import wraps
from flask import Blueprint, Response, g, request

from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success
from backend.domains.branch_ops.service import BranchOpsService
from backend.domains.branch_ops.validators import (
    BranchConflictError,
    BranchStateError,
    BranchValidationError,
)

branch_ops_bp = Blueprint('branch_ops', __name__, url_prefix='/api/branches')


def _handle_branch_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except BranchValidationError as exc:
            return api_error(str(exc), status_code=400)
        except BranchConflictError as exc:
            return api_error(str(exc), status_code=409)
        except BranchStateError as exc:
            return api_error(str(exc), status_code=409)
        except LookupError as exc:
            return api_error(str(exc), status_code=404)
    return wrapper


@branch_ops_bp.route('/directory', methods=['GET'])
@login_required
@_handle_branch_errors
def branch_directory():
    city = request.args.get('city')
    branches = BranchOpsService.list_branches(status='ACTIVE', city=city, public_view=True)
    return api_success(data={'branches': branches, 'count': len(branches)})


@branch_ops_bp.route('/nearest', methods=['GET'])
@login_required
@_handle_branch_errors
def nearest_branches():
    lat = request.args.get('lat')
    lon = request.args.get('lon')
    pincode = request.args.get('pincode')
    limit = request.args.get('limit', 5)
    matches = BranchOpsService.nearest_branches(lat=lat, lon=lon, pincode=pincode, limit=limit)
    return api_success(data={'branches': matches, 'count': len(matches)})


@branch_ops_bp.route('', methods=['POST'])
@admin_required
@_handle_branch_errors
def create_branch():
    payload = request.get_json(silent=True) or {}
    created = BranchOpsService.create_branch(payload)
    return api_success(data=created, message="Service branch onboarded", status_code=201)


@branch_ops_bp.route('', methods=['GET'])
@admin_required
@_handle_branch_errors
def list_branches():
    status = request.args.get('status')
    city = request.args.get('city')
    branch_type = request.args.get('branch_type')
    branches = BranchOpsService.list_branches(status=status, city=city, branch_type=branch_type)
    return api_success(data={'branches': branches, 'count': len(branches)})


@branch_ops_bp.route('/<int:branch_id>', methods=['GET'])
@admin_required
@_handle_branch_errors
def get_branch_detail(branch_id: int):
    detail = BranchOpsService.get_branch_detail(branch_id)
    return api_success(data=detail)


@branch_ops_bp.route('/<int:branch_id>/status', methods=['PATCH'])
@admin_required
@_handle_branch_errors
def update_branch_status(branch_id: int):
    payload = request.get_json(silent=True) or {}
    updated = BranchOpsService.update_branch_status(branch_id, payload.get('status'))
    return api_success(data=updated, message=f"Branch status updated to {updated['status']}")


@branch_ops_bp.route('/<int:branch_id>/staff', methods=['POST'])
@admin_required
@_handle_branch_errors
def assign_staff(branch_id: int):
    payload = request.get_json(silent=True) or {}
    assignment = BranchOpsService.assign_staff(branch_id, payload)
    return api_success(data=assignment, message="Technician assigned to branch", status_code=201)


@branch_ops_bp.route('/<int:branch_id>/staff/<int:assignment_id>', methods=['DELETE'])
@admin_required
@_handle_branch_errors
def relieve_staff(branch_id: int, assignment_id: int):
    relieved = BranchOpsService.relieve_staff(branch_id, assignment_id)
    return api_success(data=relieved, message="Technician relieved from branch")


@branch_ops_bp.route('/<int:branch_id>/capacity', methods=['PUT'])
@admin_required
@_handle_branch_errors
def configure_capacity(branch_id: int):
    payload = request.get_json(silent=True) or {}
    window = BranchOpsService.configure_capacity(branch_id, payload)
    return api_success(data=window, message="Capacity window saved")


@branch_ops_bp.route('/<int:branch_id>/capacity/reserve', methods=['POST'])
@admin_required
@_handle_branch_errors
def reserve_capacity(branch_id: int):
    payload = request.get_json(silent=True) or {}
    window = BranchOpsService.reserve_branch_bays(branch_id, payload)
    return api_success(data=window, message="Branch capacity reserved")


@branch_ops_bp.route('/<int:branch_id>/capacity/release', methods=['POST'])
@admin_required
@_handle_branch_errors
def release_capacity(branch_id: int):
    payload = request.get_json(silent=True) or {}
    window = BranchOpsService.release_branch_bays(branch_id, payload)
    return api_success(data=window, message="Branch capacity released")


@branch_ops_bp.route('/<int:branch_id>/royalties/preview', methods=['POST'])
@admin_required
@_handle_branch_errors
def preview_royalties(branch_id: int):
    payload = request.get_json(silent=True) or {}
    preview = BranchOpsService.preview_royalty(
        branch_id=branch_id,
        gross_revenue=payload.get('gross_revenue', 0),
        parts_passthrough=payload.get('parts_passthrough', 0),
        apply_volume_tiers=bool(payload.get('apply_volume_tiers', True)),
    )
    return api_success(data=preview)


@branch_ops_bp.route('/settlements', methods=['GET'])
@admin_required
@_handle_branch_errors
def list_settlements():
    branch_id = request.args.get('branch_id', type=int)
    period_month = request.args.get('period_month')
    rows = BranchOpsService.list_settlements(branch_id=branch_id, period_month=period_month)
    return api_success(data={'settlements': rows, 'count': len(rows)})


@branch_ops_bp.route('/<int:branch_id>/settlements', methods=['POST'])
@admin_required
@_handle_branch_errors
def create_settlement(branch_id: int):
    payload = request.get_json(silent=True) or {}
    settlement = BranchOpsService.create_royalty_settlement(
        branch_id=branch_id,
        payload=payload,
        actor_user_id=g.current_user.id,
    )
    return api_success(data=settlement, message="Royalty settlement draft created", status_code=201)


@branch_ops_bp.route('/settlements/<int:settlement_id>/approve', methods=['POST'])
@admin_required
@_handle_branch_errors
def approve_settlement(settlement_id: int):
    updated = BranchOpsService.transition_settlement(settlement_id, 'APPROVED')
    return api_success(data=updated, message="Royalty settlement approved")


@branch_ops_bp.route('/settlements/<int:settlement_id>/settle', methods=['POST'])
@admin_required
@_handle_branch_errors
def settle_settlement(settlement_id: int):
    payload = request.get_json(silent=True) or {}
    updated = BranchOpsService.transition_settlement(
        settlement_id,
        'SETTLED',
        utr_reference=payload.get('utr_reference'),
    )
    return api_success(data=updated, message="Royalty settlement marked SETTLED")


@branch_ops_bp.route('/escalations', methods=['POST'])
@admin_required
@_handle_branch_errors
def create_escalation():
    payload = request.get_json(silent=True) or {}
    created = BranchOpsService.create_escalation(payload)
    return api_success(data=created, message="Inter-branch escalation requested", status_code=201)


@branch_ops_bp.route('/escalations/<int:escalation_id>/decision', methods=['POST'])
@admin_required
@_handle_branch_errors
def decide_escalation(escalation_id: int):
    payload = request.get_json(silent=True) or {}
    decided = BranchOpsService.decide_escalation(
        escalation_id,
        next_status=payload.get('status'),
        actor_user_id=g.current_user.id,
    )
    return api_success(data=decided, message=f"Escalation {decided['status']}")


@branch_ops_bp.route('/analytics/overview', methods=['GET'])
@admin_required
@_handle_branch_errors
def analytics_overview():
    return api_success(data=BranchOpsService.network_overview())


@branch_ops_bp.route('/analytics/royalties.csv', methods=['GET'])
@admin_required
@_handle_branch_errors
def export_royalties_csv_route():
    branch_id = request.args.get('branch_id', type=int)
    period_month = request.args.get('period_month')
    csv_text = BranchOpsService.export_settlements_csv(branch_id=branch_id, period_month=period_month)
    return Response(
        csv_text,
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename="branch_royalties.csv"'},
    )
