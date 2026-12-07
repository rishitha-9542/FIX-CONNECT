"""
FIXCONNECT - Customer Subscriptions REST Blueprint (/api/subscriptions)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.customer_subscriptions.service import CustomerSubscriptionService
from backend.domains.customer_subscriptions.validators import SubscriptionDomainError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

customer_subscriptions_bp = Blueprint(
    'customer_subscriptions',
    __name__,
    url_prefix='/api/subscriptions',
)


def _handle_sub_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except SubscriptionDomainError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@customer_subscriptions_bp.route('/overview', methods=['GET'])
@login_required
@_handle_sub_errors
def get_overview():
    return api_success(data=CustomerSubscriptionService.get_overview())


@customer_subscriptions_bp.route('/plans', methods=['POST'])
@admin_required
@_handle_sub_errors
def create_plan():
    payload = request.get_json(silent=True) or {}
    res = CustomerSubscriptionService.create_plan(payload)
    return api_success(data=res, message=f"Membership plan {res['plan_code']} created", status_code=201)


@customer_subscriptions_bp.route('/enroll', methods=['POST'])
@login_required
@_handle_sub_errors
def enroll_customer():
    payload = request.get_json(silent=True) or {}
    res = CustomerSubscriptionService.enroll_customer(
        customer_id=int(payload.get('customer_id', 0)),
        plan_id=int(payload.get('plan_id', 0)),
        auto_renew=bool(payload.get('auto_renew', True)),
        start_date_iso=payload.get('start_date'),
    )
    return api_success(data=res, message=f"Subscription {res['subscription_ref']} activated", status_code=201)


@customer_subscriptions_bp.route('/<int:subscription_id>/redeem', methods=['POST'])
@login_required
@_handle_sub_errors
def redeem_benefit(subscription_id):
    payload = request.get_json(silent=True) or {}
    res = CustomerSubscriptionService.redeem_benefit(subscription_id, payload)
    return api_success(data=res, message="Membership benefit redeemed", status_code=201)


@customer_subscriptions_bp.route('/<int:subscription_id>/upgrade', methods=['POST'])
@login_required
@_handle_sub_errors
def upgrade_plan(subscription_id):
    payload = request.get_json(silent=True) or {}
    res = CustomerSubscriptionService.upgrade_plan(
        subscription_id=subscription_id,
        new_plan_id=int(payload.get('new_plan_id', 0)),
        days_remaining=int(payload.get('days_remaining', 180)),
    )
    return api_success(data=res, message="Membership tier upgraded")


@customer_subscriptions_bp.route('/<int:subscription_id>/dunning/trigger', methods=['POST'])
@admin_required
@_handle_sub_errors
def trigger_dunning(subscription_id):
    res = CustomerSubscriptionService.trigger_renewal_dunning(subscription_id)
    return api_success(data=res, message="Renewal dunning attempt processed", status_code=201)


@customer_subscriptions_bp.route('/<int:subscription_id>/recover', methods=['POST'])
@login_required
@_handle_sub_errors
def recover_payment(subscription_id):
    res = CustomerSubscriptionService.recover_payment(subscription_id)
    return api_success(data=res, message="Subscription renewed and restored")


@customer_subscriptions_bp.route('/<int:subscription_id>/cancel', methods=['POST'])
@login_required
@_handle_sub_errors
def cancel_subscription(subscription_id):
    res = CustomerSubscriptionService.cancel_subscription(subscription_id)
    return api_success(data=res, message="Subscription cancelled")
