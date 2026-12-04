"""
FIXCONNECT - Workflow Rules Validators & Schema Guards
Validates AST condition predicates, action steps, trigger events, and dispatch payloads.
"""

from decimal import Decimal, InvalidOperation
import re
from typing import Any, Dict, List

from backend.domains.workflow_rules.models import TRIGGER_EVENTS

ALLOWED_OPERATORS = ('eq', 'ne', 'gt', 'gte', 'lt', 'lte', 'in', 'contains')
NUMERIC_OPERATORS = {'gt', 'gte', 'lt', 'lte'}

ALLOWED_ACTION_TYPES = (
    'SEND_NOTIFICATION',
    'ASSIGN_PRIORITY_TECH',
    'FLAG_ADMIN_REVIEW',
    'CREATE_ESCALATION_TICKET',
    'APPLY_SURCHARGE_OR_WAIVER',
    'TRIGGER_REORDER_ALERT',
    'DISPATCH_WEBHOOK',
    'SEND_SMS_REMINDER',
    'TAG_ENTITY',
)

_FIELD_PATH_RE = re.compile(r'^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*){0,5}$')
_RULE_CODE_RE = re.compile(r'^[A-Z0-9][A-Z0-9_-]{2,47}$')
MAX_PREDICATES = 25
MAX_ACTION_STEPS = 20
MAX_DELAY_MINUTES = 43200  # 30 days


class WorkflowRuleError(Exception):
    """Typed domain validation / business rule error."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _is_scalar(value: Any) -> bool:
    return value is None or isinstance(value, (str, int, float, bool))


def _parse_bool(value: Any, field_name: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {'true', '1', 'yes'}:
            return True
        if lowered in {'false', '0', 'no'}:
            return False
    raise WorkflowRuleError(f"{field_name} must be a boolean")


def _parse_int(value: Any, field_name: str, *, min_val: int, max_val: int) -> int:
    if isinstance(value, bool):
        raise WorkflowRuleError(f"{field_name} must be an integer")
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise WorkflowRuleError(f"{field_name} must be an integer") from exc
    if parsed < min_val or parsed > max_val:
        raise WorkflowRuleError(f"{field_name} must be between {min_val} and {max_val}")
    return parsed


def validate_field_path(field_path: Any) -> str:
    cleaned = str(field_path or '').strip()
    if not _FIELD_PATH_RE.match(cleaned):
        raise WorkflowRuleError(
            f"Invalid condition field path '{cleaned}': use alphanumeric dot-paths without leading underscores"
        )
    return cleaned


def validate_condition_tree(raw_tree: Any) -> List[Dict[str, Any]]:
    if raw_tree is None:
        return []
    if not isinstance(raw_tree, list):
        raise WorkflowRuleError("condition_tree must be a list of {field, op, value} predicates")
    if len(raw_tree) > MAX_PREDICATES:
        raise WorkflowRuleError(f"condition_tree cannot exceed {MAX_PREDICATES} predicates")

    normalized: List[Dict[str, Any]] = []
    for idx, node in enumerate(raw_tree):
        if not isinstance(node, dict):
            raise WorkflowRuleError(f"Predicate at index {idx} must be an object")

        field = validate_field_path(node.get('field'))
        op = str(node.get('op') or '').strip().lower()
        if op not in ALLOWED_OPERATORS:
            raise WorkflowRuleError(f"Predicate operator '{op}' must be one of {ALLOWED_OPERATORS}")
        if 'value' not in node:
            raise WorkflowRuleError(f"Predicate for '{field}' must specify 'value'")
        value = node['value']

        if op in NUMERIC_OPERATORS:
            if isinstance(value, bool):
                raise WorkflowRuleError(f"Operator '{op}' on '{field}' requires a numeric value")
            try:
                Decimal(str(value))
            except (InvalidOperation, ValueError, TypeError) as exc:
                raise WorkflowRuleError(f"Operator '{op}' on '{field}' requires a numeric value") from exc
        elif op == 'in':
            if not isinstance(value, list) or len(value) == 0:
                raise WorkflowRuleError(f"Operator 'in' on '{field}' requires a non-empty list")
            for item in value:
                if not _is_scalar(item):
                    raise WorkflowRuleError(f"Operator 'in' items on '{field}' must be scalar values")
        elif op == 'contains':
            if not _is_scalar(value) or value is None or str(value) == '':
                raise WorkflowRuleError(f"Operator 'contains' on '{field}' requires a non-empty scalar value")
        else:
            if not _is_scalar(value):
                raise WorkflowRuleError(f"Operator '{op}' on '{field}' requires a scalar value")

        normalized.append({
            'field': field,
            'op': op,
            'value': value,
        })

    return normalized


def validate_action_steps(raw_steps: Any) -> List[Dict[str, Any]]:
    if not isinstance(raw_steps, list) or len(raw_steps) == 0:
        raise WorkflowRuleError("action_steps must be a non-empty list of action objects")
    if len(raw_steps) > MAX_ACTION_STEPS:
        raise WorkflowRuleError(f"action_steps cannot exceed {MAX_ACTION_STEPS} steps")

    normalized: List[Dict[str, Any]] = []
    for idx, step in enumerate(raw_steps):
        if not isinstance(step, dict):
            raise WorkflowRuleError(f"Action step at index {idx} must be an object")
        action_type = str(step.get('action_type') or '').strip().upper()
        if action_type not in ALLOWED_ACTION_TYPES:
            raise WorkflowRuleError(
                f"Unsupported action_type '{action_type}'; allowed: {ALLOWED_ACTION_TYPES}"
            )
        delay_raw = step.get('delay_minutes', 0)
        delay_minutes = _parse_int(
            0 if delay_raw is None else delay_raw,
            f"action_steps[{idx}].delay_minutes",
            min_val=0,
            max_val=MAX_DELAY_MINUTES,
        )
        params = step.get('params')
        if params is None:
            params = {}
        if not isinstance(params, dict):
            raise WorkflowRuleError(f"action_steps[{idx}].params must be a JSON object")

        normalized.append({
            'action_type': action_type,
            'delay_minutes': delay_minutes,
            'params': params,
        })

    return normalized


def validate_rule_create_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise WorkflowRuleError("Request body must be a JSON object")

    name = str(data.get('name') or '').strip()
    if len(name) < 2 or len(name) > 120:
        raise WorkflowRuleError("name must be between 2 and 120 characters")

    rule_code_raw = data.get('rule_code')
    rule_code = None
    if rule_code_raw is not None and str(rule_code_raw).strip():
        rule_code = str(rule_code_raw).strip().upper()
        if not _RULE_CODE_RE.match(rule_code):
            raise WorkflowRuleError("rule_code must be 3-48 uppercase alphanumeric, '_' or '-' chars")

    trigger_event = str(data.get('trigger_event') or '').strip().upper()
    if trigger_event not in TRIGGER_EVENTS:
        raise WorkflowRuleError(f"trigger_event must be one of {TRIGGER_EVENTS}")

    priority = _parse_int(
        100 if data.get('priority') is None else data.get('priority'),
        'priority',
        min_val=1,
        max_val=10000,
    )

    condition_tree = validate_condition_tree(data.get('condition_tree', []))
    action_steps = validate_action_steps(data.get('action_steps'))

    stop_on_match = _parse_bool(data.get('stop_on_match', False), 'stop_on_match')
    dry_run_only = _parse_bool(data.get('dry_run_only', False), 'dry_run_only')
    active = _parse_bool(data.get('active', True), 'active')

    return {
        'rule_code': rule_code,
        'name': name,
        'trigger_event': trigger_event,
        'priority': priority,
        'condition_tree': condition_tree,
        'action_steps': action_steps,
        'stop_on_match': stop_on_match,
        'dry_run_only': dry_run_only,
        'active': active,
    }


def validate_rule_update_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict) or not data:
        raise WorkflowRuleError("Update payload must be a non-empty JSON object")

    cleaned: Dict[str, Any] = {}
    if 'name' in data:
        name = str(data.get('name') or '').strip()
        if len(name) < 2 or len(name) > 120:
            raise WorkflowRuleError("name must be between 2 and 120 characters")
        cleaned['name'] = name

    if 'rule_code' in data:
        rule_code = str(data.get('rule_code') or '').strip().upper()
        if not _RULE_CODE_RE.match(rule_code):
            raise WorkflowRuleError("rule_code must be 3-48 uppercase alphanumeric, '_' or '-' chars")
        cleaned['rule_code'] = rule_code

    if 'trigger_event' in data:
        trigger_event = str(data.get('trigger_event') or '').strip().upper()
        if trigger_event not in TRIGGER_EVENTS:
            raise WorkflowRuleError(f"trigger_event must be one of {TRIGGER_EVENTS}")
        cleaned['trigger_event'] = trigger_event

    if 'priority' in data:
        cleaned['priority'] = _parse_int(data.get('priority'), 'priority', min_val=1, max_val=10000)

    if 'condition_tree' in data:
        cleaned['condition_tree'] = validate_condition_tree(data.get('condition_tree'))

    if 'action_steps' in data:
        cleaned['action_steps'] = validate_action_steps(data.get('action_steps'))

    if 'stop_on_match' in data:
        cleaned['stop_on_match'] = _parse_bool(data.get('stop_on_match'), 'stop_on_match')

    if 'dry_run_only' in data:
        cleaned['dry_run_only'] = _parse_bool(data.get('dry_run_only'), 'dry_run_only')

    if 'active' in data:
        cleaned['active'] = _parse_bool(data.get('active'), 'active')

    if not cleaned:
        raise WorkflowRuleError("No valid updatable fields provided")
    return cleaned


def validate_event_dispatch_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise WorkflowRuleError("Event dispatch body must be a JSON object")

    trigger_event = str(data.get('trigger_event') or '').strip().upper()
    if trigger_event not in TRIGGER_EVENTS:
        raise WorkflowRuleError(f"trigger_event must be one of {TRIGGER_EVENTS}")

    entity_ref = str(data.get('entity_ref') or '').strip()
    if not entity_ref or len(entity_ref) > 80:
        raise WorkflowRuleError("entity_ref is required (1-80 characters)")

    payload = data.get('payload')
    if payload is None:
        payload = {}
    if not isinstance(payload, dict):
        raise WorkflowRuleError("payload must be a JSON object")

    return {
        'trigger_event': trigger_event,
        'entity_ref': entity_ref,
        'payload': payload,
    }
