"""
FIXCONNECT - Audit Compliance REST Blueprint (/api/audit-compliance)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.audit_compliance.service import AuditComplianceService
from backend.domains.audit_compliance.validators import AuditComplianceError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

audit_compliance_bp = Blueprint(
    'audit_compliance',
    __name__,
    url_prefix='/api/audit-compliance',
)


def _handle_aud_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except AuditComplianceError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@audit_compliance_bp.route('/overview', methods=['GET'])
@admin_required
@_handle_aud_errors
def get_overview():
    return api_success(data=AuditComplianceService.get_overview())


@audit_compliance_bp.route('/policies', methods=['POST'])
@admin_required
@_handle_aud_errors
def create_policy():
    payload = request.get_json(silent=True) or {}
    res = AuditComplianceService.create_policy(payload)
    return api_success(data=res, message=f"Policy {res['policy_code']} saved", status_code=201)


@audit_compliance_bp.route('/consents', methods=['POST'])
@login_required
@_handle_aud_errors
def record_consent():
    payload = request.get_json(silent=True) or {}
    res = AuditComplianceService.record_consent(
        user_id=int(payload.get('user_id', 0)),
        purpose_code=payload.get('purpose_code', ''),
        granted=bool(payload.get('granted', True)),
        version_tag=payload.get('version_tag', 'v2.1'),
    )
    return api_success(data=res, message="Consent receipt logged", status_code=201)


@audit_compliance_bp.route('/dsar', methods=['POST'])
@login_required
@_handle_aud_errors
def submit_dsar():
    payload = request.get_json(silent=True) or {}
    res = AuditComplianceService.submit_dsar(
        user_id=int(payload.get('user_id', 0)),
        request_type=payload.get('request_type', 'EXPORT'),
    )
    return api_success(data=res, message=f"DSAR {res['request_ref']} submitted", status_code=201)


@audit_compliance_bp.route('/dsar/<int:dsar_id>/status', methods=['POST'])
@admin_required
@_handle_aud_errors
def process_dsar(dsar_id):
    payload = request.get_json(silent=True) or {}
    res = AuditComplianceService.process_dsar(dsar_id, payload.get('status', 'COMPLETED'))
    return api_success(data=res, message="DSAR status updated")


@audit_compliance_bp.route('/purge', methods=['POST'])
@admin_required
@_handle_aud_errors
def execute_purge():
    payload = request.get_json(silent=True) or {}
    admin_id = int(getattr(g, 'user_id', None) or 8)
    res = AuditComplianceService.execute_purge(
        policy_id=int(payload.get('policy_id', 0)),
        records_redacted=int(payload.get('records_redacted', 0)),
        admin_id=admin_id,
    )
    return api_success(data=res, message="Retention purge executed", status_code=201)
