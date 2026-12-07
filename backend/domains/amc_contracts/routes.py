"""
FIXCONNECT - AMC Contracts REST Blueprint (/api/amc)
Exposes AMC plan catalog & quoting, customer subscription & preventive visit workflows,
and admin plan management, expiration sweeping, and Ind AS 115 revenue schedules.
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import admin_required, customer_required, login_required
from backend.utils.response import api_error, api_success
from backend.domains.amc_contracts.service import AMCContractsService
from backend.domains.amc_contracts.validators import AMCError

amc_contracts_bp = Blueprint('amc_contracts', __name__, url_prefix='/api/amc')


def _handle_amc_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except AMCError as exc:
            return api_error(exc.message, errors=exc.errors, status_code=exc.status_code)
    return wrapper


@amc_contracts_bp.route('/plans', methods=['GET'])
@login_required
@_handle_amc_errors
def list_plans():
    active_only = str(request.args.get('active_only', 'true')).lower() != 'false'
    category = request.args.get('device_category')
    tier = request.args.get('tier')
    plans = AMCContractsService.list_plans(active_only=active_only, device_category=category, tier=tier)
    return api_success(data={'plans': plans, 'count': len(plans)})


@amc_contracts_bp.route('/plans/<int:plan_id>/quote', methods=['POST'])
@login_required
@_handle_amc_errors
def quote_plan(plan_id: int):
    payload = request.get_json(silent=True) or {}
    quote = AMCContractsService.quote_plan(plan_id, payload)
    return api_success(data=quote)


@amc_contracts_bp.route('/subscriptions', methods=['POST'])
@customer_required
@_handle_amc_errors
def create_subscription():
    payload = request.get_json(silent=True) or {}
    result = AMCContractsService.create_subscription(g.current_user, payload)
    return api_success(data=result, message="AMC subscription activated", status_code=201)


@amc_contracts_bp.route('/subscriptions/my', methods=['GET'])
@customer_required
@_handle_amc_errors
def list_my_subscriptions():
    subs = AMCContractsService.list_my_subscriptions(g.current_user)
    return api_success(data={'subscriptions': subs, 'count': len(subs)})


@amc_contracts_bp.route('/subscriptions/<int:sub_id>', methods=['GET'])
@login_required
@_handle_amc_errors
def get_subscription_detail(sub_id: int):
    detail = AMCContractsService.get_subscription_detail(sub_id, g.current_user)
    return api_success(data=detail)


@amc_contracts_bp.route('/subscriptions/<int:sub_id>/visits/<int:visit_id>/reschedule', methods=['POST'])
@customer_required
@_handle_amc_errors
def reschedule_visit_route(sub_id: int, visit_id: int):
    payload = request.get_json(silent=True) or {}
    visit = AMCContractsService.reschedule_subscription_visit(
        sub_id,
        visit_id,
        g.current_user,
        payload.get('scheduled_date'),
    )
    return api_success(data=visit, message="Preventive visit rescheduled")


@amc_contracts_bp.route('/subscriptions/<int:sub_id>/visits/<int:visit_id>/consume', methods=['POST'])
@customer_required
@_handle_amc_errors
def consume_visit_route(sub_id: int, visit_id: int):
    payload = request.get_json(silent=True) or {}
    res = AMCContractsService.consume_subscription_visit(
        sub_id,
        visit_id,
        g.current_user,
        booking_id=payload.get('booking_id'),
    )
    return api_success(data=res, message="AMC preventive visit consumed for zero-fee dispatch")


@amc_contracts_bp.route('/subscriptions/<int:sub_id>/renew', methods=['POST'])
@customer_required
@_handle_amc_errors
def renew_subscription_route(sub_id: int):
    payload = request.get_json(silent=True) or {}
    res = AMCContractsService.renew_subscription(sub_id, g.current_user, payload=payload)
    return api_success(data=res, message="AMC subscription renewed")


@amc_contracts_bp.route('/subscriptions/<int:sub_id>/cancel', methods=['POST'])
@customer_required
@_handle_amc_errors
def cancel_subscription_route(sub_id: int):
    payload = request.get_json(silent=True) or {}
    res = AMCContractsService.cancel_subscription(sub_id, g.current_user, reason=payload.get('reason'))
    return api_success(data=res, message="AMC subscription cancelled and prorated refund calculated")


@amc_contracts_bp.route('/plans', methods=['POST'])
@admin_required
@_handle_amc_errors
def create_plan():
    payload = request.get_json(silent=True) or {}
    plan = AMCContractsService.create_plan(payload)
    return api_success(data=plan, message="AMC plan created", status_code=201)


@amc_contracts_bp.route('/plans/<int:plan_id>', methods=['PATCH'])
@admin_required
@_handle_amc_errors
def update_plan(plan_id: int):
    payload = request.get_json(silent=True) or {}
    plan = AMCContractsService.update_plan(plan_id, payload)
    return api_success(data=plan, message="AMC plan updated")


@amc_contracts_bp.route('/subscriptions', methods=['GET'])
@admin_required
@_handle_amc_errors
def list_all_subscriptions():
    status = request.args.get('status')
    subs = AMCContractsService.list_all_subscriptions(status=status)
    return api_success(data={'subscriptions': subs, 'count': len(subs)})


@amc_contracts_bp.route('/subscriptions/<int:sub_id>/visits/<int:visit_id>/complete', methods=['POST'])
@admin_required
@_handle_amc_errors
def complete_visit_route(sub_id: int, visit_id: int):
    payload = request.get_json(silent=True) or {}
    res = AMCContractsService.complete_subscription_visit(
        sub_id,
        visit_id,
        g.current_user,
        technician_id=payload.get('technician_id'),
        notes=payload.get('inspection_notes'),
        dispatch_delay_hours=int(payload.get('dispatch_delay_hours', 0) or 0),
    )
    return api_success(data=res, message="Preventive maintenance visit completed")


@amc_contracts_bp.route('/jobs/sweep-expirations', methods=['POST'])
@admin_required
@_handle_amc_errors
def sweep_expirations_route():
    payload = request.get_json(silent=True) or {}
    summary = AMCContractsService.sweep_expirations(g.current_user, as_of_date_raw=payload.get('as_of_date'))
    return api_success(data=summary, message="AMC expiration sweep completed")


@amc_contracts_bp.route('/analytics/revenue-schedule', methods=['GET'])
@admin_required
@_handle_amc_errors
def revenue_schedule_route():
    return api_success(data=AMCContractsService.analytics_revenue_schedule())
