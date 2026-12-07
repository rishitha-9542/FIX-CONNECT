"""
FIXCONNECT - Fine-Grained RBAC Matrix & Maker-Checker Governance REST Blueprint
Mounted at /api/rbac-governance.
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.rbac_governance.service import RbacGovernanceService
from backend.domains.rbac_governance.validators import (
    RbacForbiddenError,
    RbacGovernanceError,
    validate_evaluate_payload,
)
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

rbac_governance_bp = Blueprint(
    'rbac_governance',
    __name__,
    url_prefix='/api/rbac-governance',
)


def _handle_rg_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except RbacGovernanceError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


def _client_ip() -> str | None:
    forwarded = request.headers.get('X-Forwarded-For', '')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.remote_addr


@rbac_governance_bp.route('/overview', methods=['GET'])
@admin_required
@_handle_rg_errors
def get_overview():
    res = RbacGovernanceService.get_governance_overview()
    return api_success(data=res)


@rbac_governance_bp.route('/matrix', methods=['GET'])
@admin_required
@_handle_rg_errors
def list_matrix_rules():
    active_only = str(request.args.get('active_only') or '').lower() in ('1', 'true', 'yes')
    rules = RbacGovernanceService.list_matrix_rules(
        role_name=request.args.get('role_name'),
        permission_key=request.args.get('permission_key'),
        risk_tier=request.args.get('risk_tier'),
        active_only=active_only,
    )
    return api_success(data={'rules': rules, 'count': len(rules)})


@rbac_governance_bp.route('/matrix', methods=['POST'])
@admin_required
@_handle_rg_errors
def create_matrix_rule():
    payload = request.get_json(silent=True) or {}
    if request.args.get('upsert') in ('1', 'true', 'yes'):
        payload['upsert'] = True
    res = RbacGovernanceService.create_or_upsert_matrix_rule(
        payload,
        actor_user_id=g.current_user.id,
        ip_address=_client_ip(),
    )
    status_code = 201 if res['action'] == 'created' else 200
    return api_success(
        data=res,
        message=f"Matrix rule {res['rule']['rule_ref']} {res['action']}",
        status_code=status_code,
    )


@rbac_governance_bp.route('/matrix/<int:rule_id>', methods=['PUT', 'PATCH'])
@admin_required
@_handle_rg_errors
def update_matrix_rule(rule_id: int):
    payload = request.get_json(silent=True) or {}
    rule = RbacGovernanceService.update_matrix_rule(
        rule_id=rule_id,
        payload=payload,
        actor_user_id=g.current_user.id,
        ip_address=_client_ip(),
    )
    return api_success(data={'rule': rule}, message=f"Matrix rule {rule['rule_ref']} updated")


@rbac_governance_bp.route('/matrix/<int:rule_id>', methods=['DELETE'])
@admin_required
@_handle_rg_errors
def delete_matrix_rule(rule_id: int):
    res = RbacGovernanceService.delete_matrix_rule(
        rule_id=rule_id,
        actor_user_id=g.current_user.id,
        ip_address=_client_ip(),
    )
    return api_success(data=res, message=f"Matrix rule {res['rule_ref']} deleted")


@rbac_governance_bp.route('/matrix/diff', methods=['POST'])
@admin_required
@_handle_rg_errors
def preview_matrix_diff():
    payload = request.get_json(silent=True) or {}
    res = RbacGovernanceService.preview_policy_diff(payload)
    return api_success(data=res)


@rbac_governance_bp.route('/grants', methods=['GET'])
@admin_required
@_handle_rg_errors
def list_user_grants():
    include_expired = str(request.args.get('include_expired') or '').lower() in ('1', 'true', 'yes')
    include_revoked = str(request.args.get('include_revoked') or '').lower() in ('1', 'true', 'yes')
    grants = RbacGovernanceService.list_user_grants(
        user_id=request.args.get('user_id', type=int),
        permission_key=request.args.get('permission_key'),
        include_expired=include_expired,
        include_revoked=include_revoked,
    )
    return api_success(data={'grants': grants, 'count': len(grants)})


@rbac_governance_bp.route('/grants', methods=['POST'])
@admin_required
@_handle_rg_errors
def create_user_grant():
    payload = request.get_json(silent=True) or {}
    grant = RbacGovernanceService.grant_user_override(
        payload=payload,
        actor_user_id=g.current_user.id,
        ip_address=_client_ip(),
    )
    return api_success(
        data={'grant': grant},
        message=f"User scoped grant {grant['grant_ref']} created",
        status_code=201,
    )


@rbac_governance_bp.route('/grants/<int:grant_id>/revoke', methods=['POST'])
@admin_required
@_handle_rg_errors
def revoke_user_grant(grant_id: int):
    payload = request.get_json(silent=True) or {}
    grant = RbacGovernanceService.revoke_user_grant(
        grant_id=grant_id,
        actor_user_id=g.current_user.id,
        reason=payload.get('reason'),
        ip_address=_client_ip(),
    )
    return api_success(data={'grant': grant}, message=f"User scoped grant {grant['grant_ref']} revoked")


@rbac_governance_bp.route('/evaluate', methods=['POST'])
@login_required
@_handle_rg_errors
def evaluate_capability():
    payload = request.get_json(silent=True) or {}
    data = validate_evaluate_payload(payload)
    target_user_id = data['user_id'] or g.current_user.id

    if target_user_id != g.current_user.id and (g.current_user.role or '').upper() != 'ADMIN':
        raise RbacForbiddenError("Only administrators can evaluate capabilities for other users.")

    res = RbacGovernanceService.evaluate_user_capability(
        user_id=target_user_id,
        permission_key=data['permission_key'],
        resource_scope=data['resource_scope'],
        has_approved_maker_checker=data['has_approved_maker_checker'],
        actor_user_id=g.current_user.id,
        record_audit=True,
        ip_address=_client_ip(),
    )
    return api_success(data={'evaluation': res})


@rbac_governance_bp.route('/users/<int:user_id>/capabilities', methods=['GET'])
@login_required
@_handle_rg_errors
def get_user_capabilities(user_id: int):
    if user_id != g.current_user.id and (g.current_user.role or '').upper() != 'ADMIN':
        raise RbacForbiddenError("Only administrators can inspect capabilities of other users.")
    res = RbacGovernanceService.get_user_effective_capabilities(
        user_id=user_id,
        resource_scope=request.args.get('resource_scope', 'GLOBAL'),
    )
    return api_success(data=res)


@rbac_governance_bp.route('/maker-checker/requests', methods=['GET'])
@admin_required
@_handle_rg_errors
def list_maker_checker_requests():
    rows = RbacGovernanceService.list_maker_checker_requests(
        status=request.args.get('status'),
        risk_tier=request.args.get('risk_tier'),
        maker_user_id=request.args.get('maker_user_id', type=int),
    )
    return api_success(data={'requests': rows, 'count': len(rows)})


@rbac_governance_bp.route('/maker-checker/requests', methods=['POST'])
@admin_required
@_handle_rg_errors
def create_maker_checker_request():
    payload = request.get_json(silent=True) or {}
    req = RbacGovernanceService.initiate_maker_checker_request(
        payload=payload,
        maker_user_id=g.current_user.id,
        ip_address=_client_ip(),
    )
    return api_success(
        data={'request': req},
        message=f"Maker-checker request {req['request_ref']} submitted",
        status_code=201,
    )


@rbac_governance_bp.route('/maker-checker/requests/<int:request_id>', methods=['GET'])
@admin_required
@_handle_rg_errors
def get_maker_checker_request(request_id: int):
    req = RbacGovernanceService.get_maker_checker_request(request_id)
    return api_success(data={'request': req})


@rbac_governance_bp.route('/maker-checker/requests/<int:request_id>/decide', methods=['POST'])
@admin_required
@_handle_rg_errors
def decide_maker_checker_request(request_id: int):
    payload = request.get_json(silent=True) or {}
    res = RbacGovernanceService.decide_maker_checker_request(
        request_id=request_id,
        checker_user_id=g.current_user.id,
        payload=payload,
        ip_address=_client_ip(),
    )
    return api_success(
        data=res,
        message=f"Maker-checker request {res['request']['request_ref']} updated to {res['request']['status']}",
    )


@rbac_governance_bp.route('/audits', methods=['GET'])
@admin_required
@_handle_rg_errors
def list_audits():
    audits = RbacGovernanceService.list_sensitive_audits(
        decision=request.args.get('decision'),
        risk_tier=request.args.get('risk_tier'),
        actor_user_id=request.args.get('actor_user_id', type=int),
        permission_key=request.args.get('permission_key'),
        limit=request.args.get('limit', default=100, type=int),
    )
    return api_success(data={'audits': audits, 'count': len(audits)})


@rbac_governance_bp.route('/audits/verify-chain', methods=['GET'])
@admin_required
@_handle_rg_errors
def verify_audit_chain():
    res = RbacGovernanceService.verify_audit_chain()
    return api_success(data=res)
