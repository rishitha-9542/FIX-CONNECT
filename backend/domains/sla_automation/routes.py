"""
FIXCONNECT - SLA Policy Automation & Escalation REST Blueprint (/api/sla-automation)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import admin_required
from backend.utils.response import api_error, api_success
from backend.domains.sla_automation.escalation_engine import SlaAutomationError
from backend.domains.sla_automation.service import SlaAutomationService

sla_automation_bp = Blueprint(
    'sla_automation',
    __name__,
    url_prefix='/api/sla-automation',
)


def _handle_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except SlaAutomationError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@sla_automation_bp.route('/rules', methods=['POST'])
@admin_required
@_handle_errors
def create_rule():
    rule = SlaAutomationService.create_rule(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=rule, message="SLA policy rule created", status_code=201)


@sla_automation_bp.route('/rules', methods=['GET'])
@admin_required
@_handle_errors
def list_rules():
    rows = SlaAutomationService.list_rules(
        metric_type=request.args.get('metric_type'),
        city_scope=request.args.get('city_scope'),
        active=request.args.get('active'),
    )
    return api_success(data={'rules': rows, 'count': len(rows)})


@sla_automation_bp.route('/rules/<int:rule_id>', methods=['GET'])
@admin_required
@_handle_errors
def get_rule(rule_id: int):
    rule = SlaAutomationService.get_rule(rule_id)
    return api_success(data=rule)


@sla_automation_bp.route('/rules/<int:rule_id>', methods=['PUT'])
@admin_required
@_handle_errors
def update_rule(rule_id: int):
    rule = SlaAutomationService.update_rule(
        rule_id,
        request.get_json(silent=True) or {},
    )
    return api_success(data=rule, message="SLA policy rule updated")


@sla_automation_bp.route('/rules/<int:rule_id>/toggle', methods=['POST'])
@admin_required
@_handle_errors
def toggle_rule(rule_id: int):
    payload = request.get_json(silent=True) or {}
    active = payload.get('active') if 'active' in payload else None
    rule = SlaAutomationService.toggle_rule(rule_id, active=active)
    state_label = 'activated' if rule['active'] else 'deactivated'
    return api_success(data=rule, message=f"SLA policy rule {state_label}")


@sla_automation_bp.route('/evaluate', methods=['POST'])
@admin_required
@_handle_errors
def evaluate_observation():
    result = SlaAutomationService.evaluate_observation(
        request.get_json(silent=True) or {},
    )
    status_code = 201 if result.get('created_new_event') else 200
    if result.get('created_new_event'):
        msg = f"Triggered {result['escalation']['tier_triggered']} escalation"
    elif result.get('deduplicated'):
        msg = "Escalation deduplicated within active cooldown window"
    else:
        msg = "Observation within SLA thresholds"
    return api_success(data=result, message=msg, status_code=status_code)


@sla_automation_bp.route('/sync-monitor-incidents', methods=['POST'])
@admin_required
@_handle_errors
def sync_monitor_incidents():
    payload = request.get_json(silent=True) or {}
    raw_limit = payload.get('limit', 50)
    try:
        limit = int(raw_limit)
    except (TypeError, ValueError):
        return api_error("limit must be an integer", status_code=400)
    result = SlaAutomationService.sync_from_monitor_incidents(limit=limit)
    return api_success(data=result, message="SLA monitor incidents evaluated")


@sla_automation_bp.route('/escalations', methods=['GET'])
@admin_required
@_handle_errors
def list_escalations():
    limit_raw = request.args.get('limit', '100')
    limit = int(limit_raw) if limit_raw.isdigit() else 100
    rows = SlaAutomationService.list_escalations(
        status=request.args.get('status'),
        tier_triggered=request.args.get('tier_triggered'),
        metric_type=request.args.get('metric_type'),
        booking_id=request.args.get('booking_id'),
        limit=limit,
    )
    return api_success(data={'escalations': rows, 'count': len(rows)})


@sla_automation_bp.route('/escalations/<int:escalation_id>', methods=['GET'])
@admin_required
@_handle_errors
def get_escalation(escalation_id: int):
    ev = SlaAutomationService.get_escalation(escalation_id)
    return api_success(data=ev)


@sla_automation_bp.route('/escalations/<int:escalation_id>/acknowledge', methods=['POST'])
@admin_required
@_handle_errors
def acknowledge_escalation(escalation_id: int):
    payload = request.get_json(silent=True) or {}
    ev = SlaAutomationService.acknowledge_escalation(
        escalation_id,
        actor_user_id=g.current_user.id,
        notes=payload.get('notes'),
    )
    return api_success(data=ev, message="SLA escalation acknowledged")


@sla_automation_bp.route('/escalations/<int:escalation_id>/resolve', methods=['POST'])
@admin_required
@_handle_errors
def resolve_escalation(escalation_id: int):
    payload = request.get_json(silent=True) or {}
    ev = SlaAutomationService.resolve_escalation(
        escalation_id,
        actor_user_id=g.current_user.id,
        notes=payload.get('notes'),
    )
    return api_success(data=ev, message="SLA escalation resolved")


@sla_automation_bp.route('/escalations/<int:escalation_id>/waive', methods=['POST'])
@admin_required
@_handle_errors
def waive_escalation(escalation_id: int):
    result = SlaAutomationService.apply_waiver(
        escalation_id,
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=result, message="SLA breach waiver approved", status_code=201)


@sla_automation_bp.route('/escalations/<int:escalation_id>/waiver/rollback', methods=['POST'])
@admin_required
@_handle_errors
def rollback_escalation_waiver(escalation_id: int):
    result = SlaAutomationService.rollback_waiver_by_escalation_id(
        escalation_id,
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=result, message="SLA breach waiver rolled back")


@sla_automation_bp.route('/waivers/<int:waiver_id>/rollback', methods=['POST'])
@admin_required
@_handle_errors
def rollback_waiver(waiver_id: int):
    result = SlaAutomationService.rollback_waiver_by_waiver_id(
        waiver_id,
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=result, message="SLA breach waiver rolled back")


@sla_automation_bp.route('/waivers', methods=['GET'])
@admin_required
@_handle_errors
def list_waivers():
    rows = SlaAutomationService.list_waivers(
        rolled_back=request.args.get('rolled_back'),
        reason_code=request.args.get('reason_code'),
    )
    return api_success(data={'waivers': rows, 'count': len(rows)})


@sla_automation_bp.route('/analytics/compliance', methods=['GET'])
@admin_required
@_handle_errors
def compliance_analytics():
    total_evals_raw = request.args.get('total_evaluations')
    total_evals = None
    if total_evals_raw is not None and total_evals_raw != '':
        if not total_evals_raw.isdigit():
            return api_error("total_evaluations must be a non-negative integer", status_code=400)
        total_evals = int(total_evals_raw)
    stats = SlaAutomationService.get_compliance_analytics(
        city=request.args.get('city'),
        metric_type=request.args.get('metric_type'),
        total_evaluations=total_evals,
    )
    return api_success(data=stats)
