"""
FIXCONNECT - Workflow Rules & Automation Engine REST Blueprint (/api/workflow-rules)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import admin_required
from backend.utils.response import api_error, api_success
from backend.domains.workflow_rules.service import WorkflowRuleService
from backend.domains.workflow_rules.validators import WorkflowRuleError

workflow_rules_bp = Blueprint(
    'workflow_rules',
    __name__,
    url_prefix='/api/workflow-rules',
)


def _handle_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except WorkflowRuleError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@workflow_rules_bp.route('', methods=['GET'])
@admin_required
@_handle_errors
def list_rules():
    active_raw = request.args.get('active_only')
    active_only = str(active_raw or '').lower() in {'true', '1', 'yes'}
    rows = WorkflowRuleService.list_rules(
        trigger_event=request.args.get('trigger_event'),
        active_only=active_only,
    )
    return api_success(data={'rules': rows, 'count': len(rows)})


@workflow_rules_bp.route('', methods=['POST'])
@admin_required
@_handle_errors
def create_rule():
    payload = request.get_json(silent=True)
    if payload is None:
        payload = {}
    rule = WorkflowRuleService.create_rule(payload, actor_user_id=g.current_user.id)
    return api_success(data=rule, message="Workflow rule created", status_code=201)


@workflow_rules_bp.route('/<int:rule_id>', methods=['GET'])
@admin_required
@_handle_errors
def get_rule(rule_id: int):
    rule = WorkflowRuleService.get_rule(rule_id)
    return api_success(data=rule)


@workflow_rules_bp.route('/<int:rule_id>', methods=['PUT', 'PATCH'])
@admin_required
@_handle_errors
def update_rule(rule_id: int):
    payload = request.get_json(silent=True)
    if payload is None:
        payload = {}
    rule = WorkflowRuleService.update_rule(rule_id, payload)
    return api_success(data=rule, message="Workflow rule updated")


@workflow_rules_bp.route('/<int:rule_id>', methods=['DELETE'])
@admin_required
@_handle_errors
def delete_rule(rule_id: int):
    res = WorkflowRuleService.delete_rule(rule_id)
    return api_success(data=res, message="Workflow rule deleted")


@workflow_rules_bp.route('/<int:rule_id>/toggle', methods=['POST'])
@admin_required
@_handle_errors
def toggle_rule(rule_id: int):
    payload = request.get_json(silent=True) or {}
    active_val = payload.get('active') if 'active' in payload else None
    rule = WorkflowRuleService.toggle_rule(rule_id, active=active_val)
    state_label = "activated" if rule['active'] else "paused"
    return api_success(data=rule, message=f"Workflow rule {state_label}")


@workflow_rules_bp.route('/simulate', methods=['POST'])
@admin_required
@_handle_errors
def simulate_workflow():
    payload = request.get_json(silent=True)
    if payload is None:
        payload = {}
    result = WorkflowRuleService.simulate_event(payload)
    return api_success(
        data=result,
        message=f"Dry-run simulation complete: {result['matched_count']} rule(s) matched",
    )


@workflow_rules_bp.route('/dispatch', methods=['POST'])
@admin_required
@_handle_errors
def dispatch_workflow():
    payload = request.get_json(silent=True)
    if payload is None:
        payload = {}
    result = WorkflowRuleService.dispatch_event(payload)
    return api_success(
        data=result,
        message=f"Workflow dispatch complete: {result['executed_count']} rule(s) executed",
        status_code=201,
    )


@workflow_rules_bp.route('/runs', methods=['GET'])
@admin_required
@_handle_errors
def list_runs():
    dry_raw = request.args.get('dry_run')
    dry_run = None
    if dry_raw is not None:
        dry_run = dry_raw.strip().lower() in {'true', '1', 'yes'}

    rows = WorkflowRuleService.list_runs(
        rule_id=request.args.get('rule_id', type=int),
        trigger_event=request.args.get('trigger_event'),
        status=request.args.get('status'),
        dry_run=dry_run,
        limit=request.args.get('limit', default=100, type=int),
    )
    return api_success(data={'runs': rows, 'count': len(rows)})
