"""
FIXCONNECT - Customer Referral Tiers REST Blueprint (/api/referral-tiers)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.customer_referral_tiers.service import CustomerReferralTierService
from backend.domains.customer_referral_tiers.validators import ReferralTierError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

customer_referral_tiers_bp = Blueprint(
    'customer_referral_tiers',
    __name__,
    url_prefix='/api/referral-tiers',
)


def _handle_crt_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ReferralTierError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@customer_referral_tiers_bp.route('/overview', methods=['GET'])
@login_required
@_handle_crt_errors
def get_overview():
    return api_success(data=CustomerReferralTierService.get_overview())


@customer_referral_tiers_bp.route('/tiers', methods=['POST'])
@admin_required
@_handle_crt_errors
def create_tier():
    payload = request.get_json(silent=True) or {}
    res = CustomerReferralTierService.create_tier(payload)
    return api_success(data=res, message=f"Tier {res['tier_code']} created", status_code=201)


@customer_referral_tiers_bp.route('/links', methods=['POST'])
@login_required
@_handle_crt_errors
def generate_link():
    payload = request.get_json(silent=True) or {}
    res = CustomerReferralTierService.generate_customer_link(int(payload.get('customer_id', 1)))
    return api_success(data=res, message=f"Referral code {res['referral_code']} ready", status_code=201)


@customer_referral_tiers_bp.route('/claim', methods=['POST'])
@login_required
@_handle_crt_errors
def claim_invite():
    payload = request.get_json(silent=True) or {}
    res = CustomerReferralTierService.claim_invite(
        referral_code=payload.get('referral_code', ''),
        referee_customer_id=int(payload.get('referee_customer_id', 0)),
        device_hash=payload.get('device_hash', 'DEV-UNKNOWN'),
    )
    return api_success(data=res, message="Referral invite processed", status_code=201)


@customer_referral_tiers_bp.route('/attributions/<int:attr_id>/settle', methods=['POST'])
@login_required
@_handle_crt_errors
def settle_first_job(attr_id):
    res = CustomerReferralTierService.settle_first_job(attr_id)
    return api_success(data=res, message="Referral rewards credited")
