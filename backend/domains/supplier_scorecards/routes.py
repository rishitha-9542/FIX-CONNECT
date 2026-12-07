"""
FIXCONNECT - Supplier Scorecards, KYC & CAPA Governance REST Blueprint (/api/supplier-scorecards)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import admin_required
from backend.utils.response import api_error, api_success
from backend.domains.supplier_scorecards.service import SupplierScorecardService
from backend.domains.supplier_scorecards.validators import SupplierScorecardError

supplier_scorecards_bp = Blueprint(
    'supplier_scorecards',
    __name__,
    url_prefix='/api/supplier-scorecards',
)


def _handle_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except SupplierScorecardError as exc:
            return api_error(exc.message, status_code=exc.status_code)

    return wrapper


@supplier_scorecards_bp.route('/summary', methods=['GET'])
@admin_required
@_handle_errors
def dashboard_summary():
    summary = SupplierScorecardService.get_dashboard_summary()
    return api_success(data=summary)


@supplier_scorecards_bp.route('/suppliers', methods=['GET'])
@admin_required
@_handle_errors
def list_suppliers():
    rows = SupplierScorecardService.list_suppliers(
        tier=request.args.get('tier'),
        kyc_verified=request.args.get('kyc_verified'),
        search=request.args.get('q'),
    )
    return api_success(data={'suppliers': rows, 'count': len(rows)})


@supplier_scorecards_bp.route('/suppliers', methods=['POST'])
@admin_required
@_handle_errors
def create_supplier():
    supplier = SupplierScorecardService.create_supplier(request.get_json(silent=True) or {})
    return api_success(
        data=supplier,
        message=f"Supplier {supplier['supplier_code']} onboarded",
        status_code=201,
    )


@supplier_scorecards_bp.route('/suppliers/<int:supplier_id>', methods=['GET'])
@admin_required
@_handle_errors
def get_supplier(supplier_id: int):
    detail = SupplierScorecardService.get_supplier_detail(supplier_id)
    return api_success(data=detail)


@supplier_scorecards_bp.route('/suppliers/<int:supplier_id>/verify-kyc', methods=['POST'])
@admin_required
@_handle_errors
def verify_supplier_kyc(supplier_id: int):
    supplier = SupplierScorecardService.verify_kyc(
        supplier_id,
        request.get_json(silent=True) or {},
    )
    return api_success(
        data=supplier,
        message=f"KYC verification updated for {supplier['supplier_code']}",
    )


@supplier_scorecards_bp.route('/suppliers/<int:supplier_id>/metrics', methods=['POST'])
@admin_required
@_handle_errors
def record_delivery_metric(supplier_id: int):
    res = SupplierScorecardService.record_delivery_metric(
        supplier_id,
        request.get_json(silent=True) or {},
    )
    return api_success(
        data=res,
        message=f"Scorecard {res['metric']['eval_ref']} recorded ({res['metric']['rating_grade']})",
        status_code=201,
    )


@supplier_scorecards_bp.route('/suppliers/<int:supplier_id>/metrics', methods=['GET'])
@admin_required
@_handle_errors
def list_supplier_metrics(supplier_id: int):
    rows = SupplierScorecardService.list_supplier_metrics(supplier_id)
    return api_success(data={'metrics': rows, 'count': len(rows)})


@supplier_scorecards_bp.route('/suppliers/<int:supplier_id>/capa', methods=['POST'])
@admin_required
@_handle_errors
def issue_capa(supplier_id: int):
    capa = SupplierScorecardService.issue_capa(
        supplier_id,
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(
        data=capa,
        message=f"CAPA {capa['capa_ref']} issued",
        status_code=201,
    )


@supplier_scorecards_bp.route('/capa', methods=['GET'])
@admin_required
@_handle_errors
def list_capas():
    supplier_id_raw = request.args.get('supplier_id')
    supplier_id = int(supplier_id_raw) if supplier_id_raw and supplier_id_raw.isdigit() else None
    rows = SupplierScorecardService.list_capas(
        status=request.args.get('status'),
        supplier_id=supplier_id,
    )
    return api_success(data={'capa_actions': rows, 'count': len(rows)})


@supplier_scorecards_bp.route('/capa/<int:capa_id>', methods=['PATCH'])
@admin_required
@_handle_errors
def update_capa(capa_id: int):
    capa = SupplierScorecardService.update_capa_status(
        capa_id,
        request.get_json(silent=True) or {},
    )
    return api_success(data=capa, message=f"CAPA {capa['capa_ref']} updated to {capa['status']}")


@supplier_scorecards_bp.route('/capa/<int:capa_id>/close', methods=['POST'])
@admin_required
@_handle_errors
def close_capa(capa_id: int):
    capa = SupplierScorecardService.close_capa(
        capa_id,
        request.get_json(silent=True) or {},
    )
    return api_success(data=capa, message=f"CAPA {capa['capa_ref']} verified and closed")


@supplier_scorecards_bp.route('/suppliers/<int:supplier_id>/blacklist', methods=['POST'])
@admin_required
@_handle_errors
def blacklist_supplier(supplier_id: int):
    supplier = SupplierScorecardService.blacklist_supplier(
        supplier_id,
        request.get_json(silent=True) or {},
    )
    return api_success(data=supplier, message=f"Supplier {supplier['supplier_code']} blacklisted")


@supplier_scorecards_bp.route('/suppliers/<int:supplier_id>/reinstate', methods=['POST'])
@admin_required
@_handle_errors
def reinstate_supplier(supplier_id: int):
    supplier = SupplierScorecardService.reinstate_supplier(
        supplier_id,
        request.get_json(silent=True) or {},
    )
    return api_success(
        data=supplier,
        message=f"Supplier {supplier['supplier_code']} reinstated to {supplier['tier']}",
    )
