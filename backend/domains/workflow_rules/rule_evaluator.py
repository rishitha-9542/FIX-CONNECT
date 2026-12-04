"""
FIXCONNECT - Safe, Non-eval() Workflow AST Condition Evaluator & Execution Planner
Evaluates nested dot-path predicates (`eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `in`, `contains`),
orders matching rules deterministically by priority, enforces `stop_on_match`, and
supports dry-run simulation without side effects or counter mutations.
"""

from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
import json
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple


def resolve_dot_path(payload: Mapping[str, Any], field_path: str) -> Tuple[bool, Any]:
    """
    Safely traverses nested mapping keys via dot-notation without eval() or getattr().
    Rejects private/dunder segments starting with '_'.
    """
    if not isinstance(payload, Mapping) or not isinstance(field_path, str) or not field_path.strip():
        return False, None

    current: Any = payload
    for segment in field_path.strip().split('.'):
        if not segment or segment.startswith('_'):
            return False, None
        if not isinstance(current, Mapping) or segment not in current:
            return False, None
        current = current[segment]
    return True, current


def _to_decimal(value: Any) -> Optional[Decimal]:
    """Converts numeric values (excluding bool) to Decimal for exact comparison."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, Decimal):
        return value if value.is_finite() else None
    if isinstance(value, (int, float)):
        try:
            d = Decimal(str(value))
            return d if d.is_finite() else None
        except InvalidOperation:
            return None
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return None
        try:
            d = Decimal(stripped)
            return d if d.is_finite() else None
        except InvalidOperation:
            return None
    return None


def _values_equal(actual: Any, expected: Any) -> bool:
    """Type-safe equality supporting Decimal-normalized numbers and exact scalar matching."""
    if isinstance(actual, bool) or isinstance(expected, bool):
        return isinstance(actual, bool) and isinstance(expected, bool) and actual is expected

    d_actual = _to_decimal(actual)
    d_expected = _to_decimal(expected)
    if d_actual is not None and d_expected is not None:
        return d_actual == d_expected

    return actual == expected


def evaluate_predicate(payload: Mapping[str, Any], predicate: Mapping[str, Any]) -> Dict[str, Any]:
    """Evaluates a single {field, op, value} predicate and returns a trace entry."""
    field = str(predicate.get('field') or '')
    op = str(predicate.get('op') or '').lower()
    expected = predicate.get('value')

    found, actual = resolve_dot_path(payload, field)
    passed = False

    if found:
        if op == 'eq':
            passed = _values_equal(actual, expected)
        elif op == 'ne':
            passed = not _values_equal(actual, expected)
        elif op in {'gt', 'gte', 'lt', 'lte'}:
            d_actual = _to_decimal(actual)
            d_expected = _to_decimal(expected)
            if d_actual is not None and d_expected is not None:
                if op == 'gt':
                    passed = d_actual > d_expected
                elif op == 'gte':
                    passed = d_actual >= d_expected
                elif op == 'lt':
                    passed = d_actual < d_expected
                elif op == 'lte':
                    passed = d_actual <= d_expected
        elif op == 'in':
            if isinstance(expected, (list, tuple, set)):
                passed = any(_values_equal(actual, candidate) for candidate in expected)
        elif op == 'contains':
            if isinstance(actual, str) and expected is not None:
                passed = str(expected).lower() in actual.lower()
            elif isinstance(actual, (list, tuple, set)):
                passed = any(_values_equal(item, expected) for item in actual)

    return {
        'field': field,
        'op': op,
        'expected': expected,
        'actual': actual if found else None,
        'found': found,
        'passed': bool(passed),
    }


def evaluate_condition_tree(
    payload: Mapping[str, Any],
    condition_tree: Sequence[Mapping[str, Any]],
) -> Tuple[bool, List[Dict[str, Any]]]:
    """
    Evaluates an ordered AST list of predicates with logical AND semantics.
    An empty condition list matches unconditionally.
    """
    if not isinstance(condition_tree, Sequence) or isinstance(condition_tree, (str, bytes)):
        raise ValueError("condition_tree must be a sequence of predicate objects")

    trace: List[Dict[str, Any]] = []
    all_passed = True
    for predicate in condition_tree:
        if not isinstance(predicate, Mapping):
            raise ValueError("Each condition predicate must be a mapping")
        entry = evaluate_predicate(payload, predicate)
        trace.append(entry)
        if not entry['passed']:
            all_passed = False

    return all_passed, trace


def plan_action_steps(
    action_steps: Sequence[Mapping[str, Any]],
    entity_ref: str,
    trigger_event: str,
    *,
    dry_run: bool,
) -> List[Dict[str, Any]]:
    """Builds deterministic action dispatch records for matched rules."""
    planned: List[Dict[str, Any]] = []
    mode = 'SIMULATED' if dry_run else 'DISPATCHED'
    for idx, step in enumerate(action_steps, start=1):
        action_type = str(step.get('action_type') or '').upper()
        delay_minutes = int(step.get('delay_minutes') or 0)
        params = dict(step.get('params') or {})
        planned.append({
            'step_index': idx,
            'action_type': action_type,
            'delay_minutes': delay_minutes,
            'params': params,
            'entity_ref': entity_ref,
            'trigger_event': trigger_event,
            'execution_mode': mode,
        })
    return planned


def evaluate_rules_batch(
    rules: Sequence[Any],
    *,
    trigger_event: str,
    entity_ref: str,
    payload: Mapping[str, Any],
    dry_run: bool,
) -> Dict[str, Any]:
    """
    Pure batch evaluator for a set of WorkflowRuleDefinition objects or dicts.
    Sorts active matching-trigger rules deterministically by (priority ASC, id ASC),
    evaluates predicates, plans actions, and halts if a matched rule has stop_on_match=True.
    Does NOT mutate ORM objects or database state.
    """
    candidates = [
        r for r in rules
        if bool(getattr(r, 'active', True) if not isinstance(r, Mapping) else r.get('active', True))
        and (getattr(r, 'trigger_event', None) if not isinstance(r, Mapping) else r.get('trigger_event')) == trigger_event
    ]
    candidates.sort(
        key=lambda r: (
            int(getattr(r, 'priority', 100) if not isinstance(r, Mapping) else r.get('priority', 100)),
            int(getattr(r, 'id', 0) if not isinstance(r, Mapping) else r.get('id', 0)),
        )
    )

    evaluations: List[Dict[str, Any]] = []
    matched_rules: List[Dict[str, Any]] = []
    planned_actions: List[Dict[str, Any]] = []
    stopped_early = False
    stopped_by_rule_code: Optional[str] = None

    for rule in candidates:
        t0 = time.perf_counter()
        if isinstance(rule, Mapping):
            rule_id = rule.get('id')
            rule_code = rule.get('rule_code')
            rule_name = rule.get('name')
            priority = int(rule.get('priority', 100))
            stop_on_match = bool(rule.get('stop_on_match', False))
            dry_run_only = bool(rule.get('dry_run_only', False))
            condition_tree = rule.get('condition_tree') or []
            action_steps = rule.get('action_steps') or []
        else:
            rule_id = rule.id
            rule_code = rule.rule_code
            rule_name = rule.name
            priority = int(rule.priority)
            stop_on_match = bool(rule.stop_on_match)
            dry_run_only = bool(rule.dry_run_only)
            condition_tree = json.loads(rule.condition_tree_json or '[]')
            action_steps = json.loads(rule.action_steps_json or '[]')

        effective_dry_run = bool(dry_run or dry_run_only)

        try:
            matched, trace = evaluate_condition_tree(payload, condition_tree)
            actions = (
                plan_action_steps(action_steps, entity_ref, trigger_event, dry_run=effective_dry_run)
                if matched
                else []
            )
            if matched:
                status = 'DRY_RUN_MATCHED' if effective_dry_run else 'EXECUTED'
            else:
                status = 'SKIPPED_CONDITION'
            error_detail = None
        except (ValueError, TypeError, KeyError) as exc:
            matched = False
            trace = []
            actions = []
            status = 'FAILED'
            error_detail = str(exc)

        elapsed_ms = max(0, int(round((time.perf_counter() - t0) * 1000)))

        eval_record = {
            'rule_id': rule_id,
            'rule_code': rule_code,
            'rule_name': rule_name,
            'priority': priority,
            'matched': matched,
            'dry_run': effective_dry_run,
            'stop_on_match': stop_on_match,
            'status': status,
            'duration_ms': elapsed_ms,
            'predicate_trace': trace,
            'actions': actions,
            'error': error_detail,
        }
        evaluations.append(eval_record)

        if matched:
            matched_rules.append({
                'rule_id': rule_id,
                'rule_code': rule_code,
                'rule_name': rule_name,
                'priority': priority,
                'status': status,
                'dry_run': effective_dry_run,
                'stop_on_match': stop_on_match,
                'predicate_trace': trace,
                'actions': actions,
            })
            for act in actions:
                planned_actions.append({**act, 'rule_code': rule_code, 'rule_name': rule_name})
            if stop_on_match:
                stopped_early = True
                stopped_by_rule_code = rule_code
                break

    return {
        'trigger_event': trigger_event,
        'entity_ref': entity_ref,
        'dry_run': bool(dry_run),
        'evaluated_count': len(evaluations),
        'matched_count': len(matched_rules),
        'executed_count': sum(1 for ev in evaluations if ev['status'] == 'EXECUTED'),
        'stopped_early': stopped_early,
        'stopped_by_rule_code': stopped_by_rule_code,
        'evaluations': evaluations,
        'matched_rules': matched_rules,
        'planned_actions': planned_actions,
    }
