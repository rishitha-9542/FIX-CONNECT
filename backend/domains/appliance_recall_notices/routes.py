"""
FIXCONNECT - Appliance Recall Notices REST Blueprint (/api/recall-notices)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.appliance_recall_notices.service import ApplianceRecallService
from backend.domains.appliance_recall_notices.validators import RecallNoticeError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

appliance_recall_notices_bp = Blueprint(
    'appliance_recall_notices',
    __name__,
    url_prefix='/api/recall-notices',
)


def _handle_rec_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except RecallNoticeError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@appliance_recall_notices_bp.route('/overview', methods=['GET'])
@login_required
@_handle_rec_errors
def get_overview():
    return api_success(data=ApplianceRecallService.get_overview())


@appliance_recall_notices_bp.route('/bulletins', methods=['POST'])
@admin_required
@_handle_rec_errors
def publish_bulletin():
    payload = request.get_json(silent=True) or {}
    res = ApplianceRecallService.publish_bulletin(payload)
    return api_success(data=res, message=f"Recall bulletin {res['bulletin_code']} published", status_code=201)


@appliance_recall_notices_bp.route('/match', methods=['POST'])
@login_required
@_handle_rec_errors
def match_serial():
    payload = request.get_json(silent=True) or {}
    res = ApplianceRecallService.match_customer_serial(int(payload.get('customer_id', 1)), payload.get('serial_number', ''))
    return api_success(data=res, message="Serial checked against recall registry", status_code=201)


@appliance_recall_notices_bp.route('/assets/<int:asset_id>/remedy', methods=['POST'])
@login_required
@_handle_rec_errors
def book_remedy(asset_id):
    payload = request.get_json(silent=True) or {}
    res = ApplianceRecallService.book_zero_fee_remedy(asset_id, payload.get('remedy_notes', 'Safety retrofit complete'))
    return api_success(data=res, message="Zero-fee safety recall remedy completed", status_code=201)


@appliance_recall_notices_bp.route('/bulletins/<int:bulletin_id>/claim', methods=['POST'])
@admin_required
@_handle_rec_errors
def submit_claim(bulletin_id):
    payload = request.get_json(silent=True) or {}
    res = ApplianceRecallService.submit_oem_claim(bulletin_id, float(payload.get('claim_per_unit_inr', 850.0)))
    return api_success(data=res, message="OEM reimbursement claim filed", status_code=201)
