"""
FIXCONNECT - Partner Onboarding REST Blueprint (/api/partner-onboarding)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.partner_onboarding.service import PartnerOnboardingService
from backend.domains.partner_onboarding.validators import OnboardingError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

partner_onboarding_bp = Blueprint(
    'partner_onboarding',
    __name__,
    url_prefix='/api/partner-onboarding',
)


def _handle_pob_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except OnboardingError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@partner_onboarding_bp.route('/overview', methods=['GET'])
@login_required
@_handle_pob_errors
def get_overview():
    return api_success(data=PartnerOnboardingService.get_overview())


@partner_onboarding_bp.route('/applications', methods=['POST'])
@login_required
@_handle_pob_errors
def submit_application():
    payload = request.get_json(silent=True) or {}
    res = PartnerOnboardingService.submit_application(payload)
    return api_success(data=res, message=f"Application {res['application_ref']} received", status_code=201)


@partner_onboarding_bp.route('/applications/<int:app_id>/kyc', methods=['POST'])
@admin_required
@_handle_pob_errors
def verify_kyc(app_id):
    payload = request.get_json(silent=True) or {}
    admin_id = int(getattr(g, 'user_id', None) or 8)
    res = PartnerOnboardingService.submit_and_verify_doc(
        application_id=app_id,
        payload=payload,
        admin_id=admin_id,
        status=payload.get('verification_status', 'VERIFIED'),
    )
    return api_success(data=res, message="KYC document recorded", status_code=201)


@partner_onboarding_bp.route('/applications/<int:app_id>/bgv', methods=['POST'])
@admin_required
@_handle_pob_errors
def record_bgv(app_id):
    payload = request.get_json(silent=True) or {}
    res = PartnerOnboardingService.record_bgv(
        application_id=app_id,
        agency_name=payload.get('agency_name', 'AuthBridge India'),
        police_ok=bool(payload.get('police_clearance_ok', False)),
        address_ok=bool(payload.get('address_verified_ok', False)),
    )
    return api_success(data=res, message="BGV audit recorded", status_code=201)


@partner_onboarding_bp.route('/applications/<int:app_id>/kit', methods=['POST'])
@admin_required
@_handle_pob_errors
def assign_kit(app_id):
    payload = request.get_json(silent=True) or {}
    res = PartnerOnboardingService.assign_kit(
        application_id=app_id,
        kit_sku=payload.get('kit_sku', 'FC-STARTER-KIT-V2'),
        uniform_size=payload.get('uniform_size', 'L'),
        deposit_inr=float(payload.get('security_deposit_inr', 1500.0)),
    )
    return api_success(data=res, message="Starter kit dispatched", status_code=201)
