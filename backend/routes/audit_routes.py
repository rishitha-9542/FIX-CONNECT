"""
FIXCONNECT - Audit Trail Routes (/api/audit)
Exposes endpoints for querying tamper-evident logs, integrity checks, and DPDP/GDPR compliance exports.
"""

from flask import Blueprint, request, g
from backend.services.audit_service import AuditService
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required, admin_required

audit_bp = Blueprint('audit', __name__, url_prefix='/api/audit')


@audit_bp.route('/logs', methods=['GET'])
@admin_required
def get_audit_logs():
    user_id = request.args.get('user_id', type=int)
    user_email = request.args.get('user_email')
    category = request.args.get('category')
    action = request.args.get('action')
    severity = request.args.get('severity')
    resource_type = request.args.get('resource_type')
    limit = request.args.get('limit', default=50, type=int)
    offset = request.args.get('offset', default=0, type=int)

    data = AuditService.query_events(
        user_id=user_id,
        user_email=user_email,
        category=category,
        action=action,
        severity=severity,
        resource_type=resource_type,
        limit=limit,
        offset=offset
    )
    return api_success(data=data)


@audit_bp.route('/verify-integrity', methods=['GET'])
@admin_required
def verify_ledger():
    is_valid, violations = AuditService.verify_ledger_integrity()
    return api_success(data={
        "is_valid": is_valid,
        "violations": violations
    })


@audit_bp.route('/security-summary', methods=['GET'])
@admin_required
def get_security_summary():
    hours = request.args.get('hours', default=24, type=int)
    summary = AuditService.get_security_summary(hours=hours)
    return api_success(data=summary)


@audit_bp.route('/export/customer/<int:customer_id>', methods=['GET'])
@admin_required
def export_customer_compliance_report(customer_id):
    report = AuditService.export_compliance_report(customer_id, g.current_user.id)
    return api_success(data=report)
