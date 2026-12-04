"""
FIXCONNECT - Customer Loyalty REST Blueprint (/api/loyalty)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.customer_loyalty.service import CustomerLoyaltyService
from backend.domains.customer_loyalty.validators import LoyaltyError
from backend.middleware.auth_middleware import admin_required, roles_required
from backend.utils.response import api_error, api_success

customer_loyalty_bp = Blueprint('customer_loyalty', __name__, url_prefix='/api/loyalty')


def _handle_loyalty_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except LoyaltyError as exc:
            return api_error(exc.message, errors=exc.errors, status_code=exc.status_code)
    return wrapper


@customer_loyalty_bp.route('/wallet', methods=['GET'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_loyalty_errors
def get_wallet():
    customer_id = request.args.get('customer_id')
    wallet = CustomerLoyaltyService.get_wallet(g.current_user, customer_id=customer_id)
    return api_success(data=wallet, message="Loyalty wallet retrieved")


@customer_loyalty_bp.route('/wallet/preferences', methods=['PATCH'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_loyalty_errors
def update_wallet_preferences():
    payload = request.get_json(silent=True) or {}
    wallet = CustomerLoyaltyService.update_preferences(g.current_user, payload)
    return api_success(data=wallet, message="Wallet preferences updated")


@customer_loyalty_bp.route('/ledger', methods=['GET'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_loyalty_errors
def get_ledger():
    customer_id = request.args.get('customer_id')
    txn_type = request.args.get('txn_type')
    limit = request.args.get('limit', 50)
    data = CustomerLoyaltyService.get_ledger(
        g.current_user,
        customer_id=customer_id,
        txn_type=txn_type,
        limit=limit,
    )
    return api_success(data=data)


@customer_loyalty_bp.route('/earn', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_loyalty_errors
def earn_booking_coins():
    payload = request.get_json(silent=True) or {}
    res = CustomerLoyaltyService.earn_booking_coins(g.current_user, payload)
    return api_success(data=res, message="Booking loyalty coins credited", status_code=201)


@customer_loyalty_bp.route('/redeem/preview', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_loyalty_errors
def preview_redemption():
    payload = request.get_json(silent=True) or {}
    res = CustomerLoyaltyService.preview_redemption(g.current_user, payload)
    return api_success(data=res)


@customer_loyalty_bp.route('/redeem', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_loyalty_errors
def redeem_on_invoice():
    payload = request.get_json(silent=True) or {}
    res = CustomerLoyaltyService.redeem_on_invoice(g.current_user, payload)
    return api_success(data=res, message="Loyalty rewards applied to invoice")


@customer_loyalty_bp.route('/referrals/apply', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_loyalty_errors
def apply_referral():
    payload = request.get_json(silent=True) or {}
    res = CustomerLoyaltyService.apply_referral(g.current_user, payload)
    return api_success(data=res, message="Referral code applied", status_code=201)


@customer_loyalty_bp.route('/referrals', methods=['GET'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_loyalty_errors
def list_referrals():
    customer_id = request.args.get('customer_id')
    res = CustomerLoyaltyService.list_referrals(g.current_user, customer_id=customer_id)
    return api_success(data=res)


@customer_loyalty_bp.route('/referrals/<int:referral_id>/qualify', methods=['POST'])
@admin_required
@_handle_loyalty_errors
def qualify_referral(referral_id: int):
    res = CustomerLoyaltyService.qualify_referral(g.current_user, referral_id)
    return api_success(data=res, message="Referral qualified and rewarded")


@customer_loyalty_bp.route('/vouchers', methods=['GET'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_loyalty_errors
def list_vouchers():
    customer_id = request.args.get('customer_id')
    status = request.args.get('status')
    res = CustomerLoyaltyService.list_vouchers(g.current_user, customer_id=customer_id, status=status)
    return api_success(data=res)


@customer_loyalty_bp.route('/birthday-gift', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_loyalty_errors
def claim_birthday_gift():
    payload = request.get_json(silent=True) or {}
    res = CustomerLoyaltyService.claim_birthday_gift(g.current_user, payload)
    return api_success(data=res, message="Birthday gift claimed", status_code=201)


@customer_loyalty_bp.route('/admin/adjust', methods=['POST'])
@admin_required
@_handle_loyalty_errors
def admin_adjust():
    payload = request.get_json(silent=True) or {}
    res = CustomerLoyaltyService.admin_adjust_coins(g.current_user, payload)
    return api_success(data=res, message="Coin balance adjusted")


@customer_loyalty_bp.route('/admin/expire', methods=['POST'])
@admin_required
@_handle_loyalty_errors
def admin_expire():
    payload = request.get_json(silent=True) or {}
    res = CustomerLoyaltyService.expire_stale_coins(g.current_user, as_of_raw=payload.get('as_of_date'))
    return api_success(data=res, message="Coin expiry sweep completed")


@customer_loyalty_bp.route('/analytics/overview', methods=['GET'])
@admin_required
@_handle_loyalty_errors
def analytics_overview():
    res = CustomerLoyaltyService.analytics_overview(g.current_user)
    return api_success(data=res)
