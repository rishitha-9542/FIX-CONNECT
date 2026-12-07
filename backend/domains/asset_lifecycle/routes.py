"""
FIXCONNECT - Asset Lifecycle & Repair-vs-Replace Advisor REST Blueprint (/api/asset-lifecycle)
"""

from functools import wraps
from flask import Blueprint, Response, g, request

from backend.domains.asset_lifecycle.service import AssetLifecycleService
from backend.domains.asset_lifecycle.validators import AssetLifecycleError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

asset_lifecycle_bp = Blueprint(
    'asset_lifecycle',
    __name__,
    url_prefix='/api/asset-lifecycle',
)


def _handle_al_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except AssetLifecycleError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


def _actor_scope():
    user = g.current_user
    if user.role == 'ADMIN':
        return None, True
    cust = getattr(user, 'customer_profile', None)
    return (cust.id if cust else -1), False


@asset_lifecycle_bp.route('/overview', methods=['GET'])
@login_required
@_handle_al_errors
def get_overview():
    cust_id, _ = _actor_scope()
    return api_success(data=AssetLifecycleService.get_fleet_overview(customer_id=cust_id))


@asset_lifecycle_bp.route('/assets', methods=['GET'])
@login_required
@_handle_al_errors
def list_assets():
    cust_id, _ = _actor_scope()
    data = AssetLifecycleService.list_assets(
        customer_id=cust_id,
        category=request.args.get('category'),
        status=request.args.get('status'),
    )
    return api_success(data={'assets': data, 'total': len(data)})


@asset_lifecycle_bp.route('/assets', methods=['POST'])
@login_required
@_handle_al_errors
def register_asset():
    cust_id, is_admin = _actor_scope()
    payload = request.get_json(silent=True) or {}
    target_customer_id = int(payload['customer_id']) if (is_admin and payload.get('customer_id')) else cust_id
    if target_customer_id is None or target_customer_id < 1:
        return api_error("Customer profile required to register an appliance asset", status_code=403)
    res = AssetLifecycleService.register_asset(target_customer_id, payload)
    return api_success(data=res, message=f"Appliance {res['asset_code']} registered", status_code=201)


@asset_lifecycle_bp.route('/assets/<int:asset_id>/status', methods=['PATCH'])
@login_required
@_handle_al_errors
def update_asset_status(asset_id):
    cust_id, is_admin = _actor_scope()
    payload = request.get_json(silent=True) or {}
    res = AssetLifecycleService.update_asset_status(asset_id, payload.get('status'), cust_id, is_admin)
    return api_success(data=res, message="Asset status updated")


@asset_lifecycle_bp.route('/assets/<int:asset_id>/telemetry', methods=['POST'])
@login_required
@_handle_al_errors
def ingest_error_telemetry(asset_id):
    cust_id, is_admin = _actor_scope()
    payload = request.get_json(silent=True) or {}
    res = AssetLifecycleService.ingest_error_telemetry(asset_id, payload, cust_id, is_admin)
    return api_success(data=res, message="Error telemetry decoded and persisted", status_code=201)


@asset_lifecycle_bp.route('/assets/<int:asset_id>/telemetry', methods=['GET'])
@login_required
@_handle_al_errors
def list_asset_telemetry(asset_id):
    cust_id, is_admin = _actor_scope()
    rows = AssetLifecycleService.list_telemetry(asset_id, cust_id, is_admin)
    return api_success(data={'events': rows, 'total': len(rows)})


@asset_lifecycle_bp.route('/pm-schedules', methods=['GET'])
@login_required
@_handle_al_errors
def list_pm_schedules():
    cust_id, _ = _actor_scope()
    rows = AssetLifecycleService.list_pm_schedules(customer_id=cust_id, status=request.args.get('status'))
    return api_success(data={'schedules': rows, 'total': len(rows)})


@asset_lifecycle_bp.route('/assets/<int:asset_id>/pm-schedules', methods=['POST'])
@login_required
@_handle_al_errors
def create_pm_schedule(asset_id):
    cust_id, is_admin = _actor_scope()
    payload = request.get_json(silent=True) or {}
    res = AssetLifecycleService.create_pm_schedule(asset_id, payload, cust_id, is_admin)
    return api_success(data=res, message="Preventive schedule added", status_code=201)


@asset_lifecycle_bp.route('/pm-schedules/<int:schedule_id>/status', methods=['PATCH'])
@login_required
@_handle_al_errors
def update_pm_status(schedule_id):
    cust_id, is_admin = _actor_scope()
    payload = request.get_json(silent=True) or {}
    res = AssetLifecycleService.update_pm_status(
        schedule_id,
        payload.get('status'),
        payload.get('completed_booking_id'),
        cust_id,
        is_admin,
    )
    return api_success(data=res, message="PM schedule updated")


@asset_lifecycle_bp.route('/assets/<int:asset_id>/evaluate', methods=['POST'])
@login_required
@_handle_al_errors
def evaluate_repair_replace(asset_id):
    cust_id, is_admin = _actor_scope()
    payload = request.get_json(silent=True) or {}
    res = AssetLifecycleService.create_repair_replace_evaluation(asset_id, payload, cust_id, is_admin)
    return api_success(data=res, message=f"Evaluation decision: {res['recommendation']}", status_code=201)


@asset_lifecycle_bp.route('/evaluations', methods=['GET'])
@login_required
@_handle_al_errors
def list_evaluations():
    cust_id, _ = _actor_scope()
    rows = AssetLifecycleService.list_evaluations(customer_id=cust_id)
    return api_success(data={'evaluations': rows, 'total': len(rows)})


@asset_lifecycle_bp.route('/export.csv', methods=['GET'])
@admin_required
@_handle_al_errors
def export_assets_csv():
    csv_text = AssetLifecycleService.export_fleet_csv()
    return Response(
        csv_text,
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename="fixconnect_asset_fleet.csv"'},
    )
