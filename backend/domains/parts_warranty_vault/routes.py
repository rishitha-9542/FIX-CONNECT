"""
FIXCONNECT - Parts Authenticity, Recall & Refrigerant Vault REST Blueprint (/api/parts-vault)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.parts_warranty_vault.service import PartsVaultService
from backend.domains.parts_warranty_vault.validators import PartsVaultError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

parts_warranty_vault_bp = Blueprint(
    'parts_warranty_vault',
    __name__,
    url_prefix='/api/parts-vault',
)


def _handle_pw_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except PartsVaultError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@parts_warranty_vault_bp.route('/overview', methods=['GET'])
@login_required
@_handle_pw_errors
def get_overview():
    return api_success(data=PartsVaultService.get_compliance_overview())


@parts_warranty_vault_bp.route('/seals', methods=['POST'])
@admin_required
@_handle_pw_errors
def register_seal():
    payload = request.get_json(silent=True) or {}
    res = PartsVaultService.register_oem_seal(payload)
    return api_success(data=res, message=f"OEM seal {res['seal_code']} registered", status_code=201)


@parts_warranty_vault_bp.route('/seals/verify', methods=['POST'])
@login_required
@_handle_pw_errors
def verify_seal():
    payload = request.get_json(silent=True) or {}
    res = PartsVaultService.verify_part_seal(payload.get('serial_number'), payload.get('hmac_signature'))
    return api_success(data=res)


@parts_warranty_vault_bp.route('/recalls', methods=['POST'])
@admin_required
@_handle_pw_errors
def create_recall():
    payload = request.get_json(silent=True) or {}
    res = PartsVaultService.create_recall_campaign(payload)
    return api_success(data=res, message=f"Recall {res['campaign_ref']} activated", status_code=201)


@parts_warranty_vault_bp.route('/recalls/<int:campaign_id>/claims', methods=['POST'])
@admin_required
@_handle_pw_errors
def submit_recall_claim(campaign_id):
    payload = request.get_json(silent=True) or {}
    res = PartsVaultService.submit_recall_claim(
        campaign_id,
        payload.get('seal_id'),
        payload.get('replacement_cost_inr', 0),
        payload.get('labor_allowance_inr', 350),
    )
    return api_success(data=res, message="Recall claim submitted", status_code=201)


@parts_warranty_vault_bp.route('/refrigerant-logs', methods=['POST'])
@login_required
@_handle_pw_errors
def log_refrigerant():
    payload = request.get_json(silent=True) or {}
    user = g.current_user
    if user.role == 'TECHNICIAN' and user.technician_profile:
        payload['technician_id'] = user.technician_profile.id
    res = PartsVaultService.log_refrigerant_handling(payload)
    return api_success(data=res, message="Refrigerant mass-balance log persisted", status_code=201)
