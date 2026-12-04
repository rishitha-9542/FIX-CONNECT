"""
FIXCONNECT - GRN Receiving & Warehouse Putaway REST Blueprint (/api/grn-warehouse)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import admin_required
from backend.utils.response import api_error, api_success
from backend.domains.grn_warehouse.service import GRNWarehouseService
from backend.domains.grn_warehouse.validators import GRNWarehouseError

grn_warehouse_bp = Blueprint('grn_warehouse', __name__, url_prefix='/api/grn-warehouse')


def _handle_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except GRNWarehouseError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@grn_warehouse_bp.route('/bins', methods=['POST'])
@admin_required
@_handle_errors
def create_bin():
    slot = GRNWarehouseService.create_bin(request.get_json(silent=True) or {})
    return api_success(data=slot, message=f"Bin {slot['bin_code']} created", status_code=201)


@grn_warehouse_bp.route('/bins', methods=['GET'])
@admin_required
@_handle_errors
def list_bins():
    rows = GRNWarehouseService.list_bins(zone_type=request.args.get('zone_type'))
    return api_success(data={'bins': rows, 'count': len(rows)})


@grn_warehouse_bp.route('/grns', methods=['POST'])
@admin_required
@_handle_errors
def create_grn():
    res = GRNWarehouseService.create_grn(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=res, message=f"GRN {res['grn']['grn_number']} logged at dock", status_code=201)


@grn_warehouse_bp.route('/grns', methods=['GET'])
@admin_required
@_handle_errors
def list_grns():
    rows = GRNWarehouseService.list_grns(status=request.args.get('status'))
    return api_success(data={'grns': rows, 'count': len(rows)})


@grn_warehouse_bp.route('/grns/<int:grn_id>/qc', methods=['POST'])
@admin_required
@_handle_errors
def inspect_grn(grn_id: int):
    res = GRNWarehouseService.inspect_grn_qc(
        grn_id,
        request.get_json(silent=True) or {},
        inspector_user_id=g.current_user.id,
    )
    return api_success(data=res, message=f"Dock QC verdict: {res['inspection']['lot_verdict']}")


@grn_warehouse_bp.route('/grns/<int:grn_id>/putaway', methods=['POST'])
@admin_required
@_handle_errors
def putaway_grn(grn_id: int):
    payload = request.get_json(silent=True) or {}
    bin_id = int(payload.get('bin_id') or 0)
    res = GRNWarehouseService.putaway_to_bin(grn_id, bin_id=bin_id)
    return api_success(data=res, message=f"Accepted stock put away to {res['bin']['bin_code']}")


@grn_warehouse_bp.route('/variance-claims', methods=['GET'])
@admin_required
@_handle_errors
def list_claims():
    rows = GRNWarehouseService.list_variance_claims()
    return api_success(data={'claims': rows, 'count': len(rows)})


@grn_warehouse_bp.route('/variance-claims/<int:claim_id>/status', methods=['POST'])
@admin_required
@_handle_errors
def update_claim_status(claim_id: int):
    payload = request.get_json(silent=True) or {}
    claim = GRNWarehouseService.update_variance_claim(claim_id, status=str(payload.get('status') or ''))
    return api_success(data=claim, message=f"Variance claim updated to {claim['status']}")
