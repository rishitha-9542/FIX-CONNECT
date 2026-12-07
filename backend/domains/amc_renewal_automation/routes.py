"""
FIXCONNECT - AMC Renewal Automation REST Blueprint (/api/amc-renewals)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.amc_renewal_automation.service import AmcRenewalAutomationService
from backend.domains.amc_renewal_automation.validators import AmcRenewalError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

amc_renewal_automation_bp = Blueprint(
    'amc_renewal_automation',
    __name__,
    url_prefix='/api/amc-renewals',
)


def _handle_amc_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except AmcRenewalError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@amc_renewal_automation_bp.route('/overview', methods=['GET'])
@login_required
@_handle_amc_errors
def get_overview():
    return api_success(data=AmcRenewalAutomationService.get_overview())


@amc_renewal_automation_bp.route('/rules', methods=['POST'])
@admin_required
@_handle_amc_errors
def create_rule():
    payload = request.get_json(silent=True) or {}
    res = AmcRenewalAutomationService.create_rule(payload)
    return api_success(data=res, message=f"Rule {res['rule_code']} saved", status_code=201)


@amc_renewal_automation_bp.route('/candidates', methods=['POST'])
@login_required
@_handle_amc_errors
def register_candidate():
    payload = request.get_json(silent=True) or {}
    res = AmcRenewalAutomationService.register_candidate(
        customer_id=int(payload.get('customer_id', 1)),
        contract_ref=payload.get('contract_ref', ''),
        appliance_count=int(payload.get('appliance_count', 1)),
        days_to_expiry=int(payload.get('days_to_expiry', 15)),
        base_renewal_inr=float(payload.get('base_renewal_inr', 0.0)),
    )
    return api_success(data=res, message=f"Candidate {res['candidate_ref']} registered", status_code=201)


@amc_renewal_automation_bp.route('/candidates/<int:candidate_id>/quote', methods=['POST'])
@login_required
@_handle_amc_errors
def generate_quote(candidate_id):
    payload = request.get_json(silent=True) or {}
    res = AmcRenewalAutomationService.generate_quote(candidate_id, payload.get('rule_id'))
    return api_success(data=res, message=f"Quote {res['quote_ref']} sent", status_code=201)


@amc_renewal_automation_bp.route('/quotes/<int:quote_id>/accept', methods=['POST'])
@login_required
@_handle_amc_errors
def accept_quote(quote_id):
    payload = request.get_json(silent=True) or {}
    res = AmcRenewalAutomationService.accept_quote(quote_id, payload.get('payment_ref', 'UPI-RENEW'))
    return api_success(data=res, message="AMC contract renewed")
