"""
FIXCONNECT - B2B Enterprise Facilities REST Blueprint (/api/b2b)
"""

from functools import wraps
from flask import Blueprint, Response, g, request

from backend.middleware.auth_middleware import admin_required
from backend.utils.response import api_error, api_success
from backend.domains.b2b_facilities.service import B2BFacilitiesService
from backend.domains.b2b_facilities.validators import B2BError

b2b_facilities_bp = Blueprint('b2b_facilities', __name__, url_prefix='/api/b2b')


def _handle_b2b_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except B2BError as exc:
            return api_error(exc.message, errors=exc.errors, status_code=exc.status_code)
    return wrapper


@b2b_facilities_bp.route('/accounts', methods=['POST'])
@admin_required
@_handle_b2b_errors
def create_account():
    acc = B2BFacilitiesService.create_account(request.get_json(silent=True) or {})
    return api_success(data=acc, message="B2B account onboarded", status_code=201)


@b2b_facilities_bp.route('/accounts', methods=['GET'])
@admin_required
@_handle_b2b_errors
def list_accounts():
    accounts = B2BFacilitiesService.list_accounts(status=request.args.get('status'))
    return api_success(data={'accounts': accounts, 'count': len(accounts)})


@b2b_facilities_bp.route('/accounts/<int:account_id>', methods=['GET'])
@admin_required
@_handle_b2b_errors
def get_account_detail(account_id: int):
    return api_success(data=B2BFacilitiesService.get_account_detail(account_id))


@b2b_facilities_bp.route('/accounts/<int:account_id>/status', methods=['PATCH'])
@admin_required
@_handle_b2b_errors
def update_account_status(account_id: int):
    payload = request.get_json(silent=True) or {}
    updated = B2BFacilitiesService.update_account_status(account_id, payload.get('status'))
    return api_success(data=updated, message=f"B2B account updated to {updated['status']}")


@b2b_facilities_bp.route('/accounts/<int:account_id>/sites', methods=['POST'])
@admin_required
@_handle_b2b_errors
def add_site(account_id: int):
    site = B2BFacilitiesService.add_site(account_id, request.get_json(silent=True) or {})
    return api_success(data=site, message="Facility site registered", status_code=201)


@b2b_facilities_bp.route('/sites/<int:site_id>/assets', methods=['POST'])
@admin_required
@_handle_b2b_errors
def register_asset(site_id: int):
    asset = B2BFacilitiesService.register_asset(site_id, request.get_json(silent=True) or {})
    return api_success(data=asset, message="Commercial asset registered", status_code=201)


@b2b_facilities_bp.route('/work-orders', methods=['POST'])
@admin_required
@_handle_b2b_errors
def create_work_order():
    wo = B2BFacilitiesService.create_work_order(request.get_json(silent=True) or {}, actor_user_id=g.current_user.id)
    return api_success(data=wo, message="Commercial work order created", status_code=201)


@b2b_facilities_bp.route('/work-orders', methods=['GET'])
@admin_required
@_handle_b2b_errors
def list_work_orders():
    wos = B2BFacilitiesService.list_work_orders(
        account_id=request.args.get('account_id', type=int),
        status=request.args.get('status'),
    )
    return api_success(data={'work_orders': wos, 'count': len(wos)})


@b2b_facilities_bp.route('/work-orders/<int:wo_id>/transition', methods=['POST'])
@admin_required
@_handle_b2b_errors
def transition_work_order(wo_id: int):
    wo = B2BFacilitiesService.transition_work_order(wo_id, request.get_json(silent=True) or {})
    return api_success(data=wo, message=f"Work order transitioned to {wo['status']}")


@b2b_facilities_bp.route('/jobs/auto-schedule-pm', methods=['POST'])
@admin_required
@_handle_b2b_errors
def run_pm_planner():
    payload = request.get_json(silent=True) or {}
    result = B2BFacilitiesService.run_pm_planner(
        account_id=payload.get('account_id'),
        actor_user_id=g.current_user.id,
    )
    return api_success(data=result, message="B2B preventive maintenance planner executed")


@b2b_facilities_bp.route('/accounts/<int:account_id>/invoices/consolidate', methods=['POST'])
@admin_required
@_handle_b2b_errors
def generate_invoice(account_id: int):
    payload = request.get_json(silent=True) or {}
    inv = B2BFacilitiesService.generate_consolidated_invoice(account_id, payload.get('billing_period'))
    return api_success(data=inv, message="Consolidated GST invoice generated", status_code=201)


@b2b_facilities_bp.route('/invoices/<int:invoice_id>/pay', methods=['POST'])
@admin_required
@_handle_b2b_errors
def pay_invoice(invoice_id: int):
    payload = request.get_json(silent=True) or {}
    inv = B2BFacilitiesService.record_invoice_payment(invoice_id, payload.get('amount'))
    return api_success(data=inv, message=f"Invoice payment recorded ({inv['status']})")


@b2b_facilities_bp.route('/analytics/overview', methods=['GET'])
@admin_required
@_handle_b2b_errors
def analytics_overview():
    return api_success(data=B2BFacilitiesService.analytics_overview())


@b2b_facilities_bp.route('/analytics/ar-aging.csv', methods=['GET'])
@admin_required
@_handle_b2b_errors
def export_ar_aging():
    csv_text = B2BFacilitiesService.export_aging_csv(account_id=request.args.get('account_id', type=int))
    return Response(
        csv_text,
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename="b2b_ar_aging.csv"'},
    )
