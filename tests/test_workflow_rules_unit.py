"""
Unit tests for Workflow Rules AST condition evaluator, priority engine, and validators.
"""

import pytest

from backend.domains.workflow_rules.rule_evaluator import (
    evaluate_condition_tree,
    evaluate_predicate,
    evaluate_rules_batch,
    resolve_dot_path,
)
from backend.domains.workflow_rules.validators import (
    WorkflowRuleError,
    validate_event_dispatch_payload,
    validate_rule_create_payload,
    validate_rule_update_payload,
)


def test_resolve_dot_path_and_dunder_safety():
    payload = {
        'booking': {'city': 'Vijayawada', 'meta': {'tier': 'VIP'}},
        '_internal': {'secret': 'nope'},
        'items': ['AC', 'FRIDGE'],
    }
    assert resolve_dot_path(payload, 'booking.city') == (True, 'Vijayawada')
    assert resolve_dot_path(payload, 'booking.meta.tier') == (True, 'VIP')
    assert resolve_dot_path(payload, 'booking.missing') == (False, None)
    assert resolve_dot_path(payload, 'booking.city.nested') == (False, None)
    # Private/dunder segments must never resolve
    assert resolve_dot_path(payload, '_internal.secret') == (False, None)
    assert resolve_dot_path(payload, 'booking.__class__') == (False, None)


def test_all_ast_operators_and_decimal_boolean_safety():
    payload = {
        'invoice': {'total': 2500.50, 'retries': 3, 'status': 'FAILED', 'paid': False},
        'booking': {'city': 'Vijayawada', 'tags': ['AC', 'URGENT']},
        'issue': 'Split AC Compressor Noise',
    }

    assert evaluate_predicate(payload, {'field': 'invoice.total', 'op': 'eq', 'value': 2500.5})['passed'] is True
    assert evaluate_predicate(payload, {'field': 'invoice.status', 'op': 'ne', 'value': 'PAID'})['passed'] is True
    assert evaluate_predicate(payload, {'field': 'invoice.total', 'op': 'gt', 'value': 2500})['passed'] is True
    assert evaluate_predicate(payload, {'field': 'invoice.retries', 'op': 'gte', 'value': 3})['passed'] is True
    assert evaluate_predicate(payload, {'field': 'invoice.retries', 'op': 'lt', 'value': 4})['passed'] is True
    assert evaluate_predicate(payload, {'field': 'invoice.retries', 'op': 'lte', 'value': 3})['passed'] is True
    assert evaluate_predicate(payload, {'field': 'booking.city', 'op': 'in', 'value': ['Guntur', 'Vijayawada']})['passed'] is True
    assert evaluate_predicate(payload, {'field': 'issue', 'op': 'contains', 'value': 'compressor'})['passed'] is True
    assert evaluate_predicate(payload, {'field': 'booking.tags', 'op': 'contains', 'value': 'URGENT'})['passed'] is True

    # Boolean must never coerce as integer 0/1 in numeric operators
    assert evaluate_predicate({'flag': True}, {'field': 'flag', 'op': 'gte', 'value': 1})['passed'] is False
    assert evaluate_predicate({'flag': True}, {'field': 'flag', 'op': 'eq', 'value': 1})['passed'] is False
    assert evaluate_predicate({'flag': False}, {'field': 'flag', 'op': 'eq', 'value': False})['passed'] is True

    # Missing field fails gracefully
    assert evaluate_predicate(payload, {'field': 'customer.vip', 'op': 'ne', 'value': 'NO'})['passed'] is False


def test_evaluate_condition_tree_and_batch_priority_stop_on_match():
    matched_empty, _ = evaluate_condition_tree({'a': 1}, [])
    assert matched_empty is True

    rules = [
        {
            'id': 3,
            'rule_code': 'WFL-LOW-PRIO',
            'name': 'Low priority fallback',
            'trigger_event': 'PAYMENT_FAILED',
            'priority': 200,
            'active': True,
            'stop_on_match': False,
            'dry_run_only': False,
            'condition_tree': [{'field': 'invoice.total', 'op': 'gt', 'value': 100}],
            'action_steps': [{'action_type': 'SEND_SMS_REMINDER', 'delay_minutes': 15, 'params': {}}],
        },
        {
            'id': 1,
            'rule_code': 'WFL-INACTIVE',
            'name': 'Disabled rule',
            'trigger_event': 'PAYMENT_FAILED',
            'priority': 1,
            'active': False,
            'stop_on_match': True,
            'dry_run_only': False,
            'condition_tree': [],
            'action_steps': [{'action_type': 'FLAG_ADMIN_REVIEW', 'delay_minutes': 0, 'params': {}}],
        },
        {
            'id': 2,
            'rule_code': 'WFL-HIGH-PRIO-STOP',
            'name': 'High priority escalation',
            'trigger_event': 'PAYMENT_FAILED',
            'priority': 10,
            'active': True,
            'stop_on_match': True,
            'dry_run_only': False,
            'condition_tree': [
                {'field': 'invoice.total', 'op': 'gte', 'value': 2000},
                {'field': 'invoice.retries', 'op': 'gte', 'value': 2},
            ],
            'action_steps': [
                {'action_type': 'CREATE_ESCALATION_TICKET', 'delay_minutes': 0, 'params': {'queue': 'FINANCE'}},
            ],
        },
    ]

    sim = evaluate_rules_batch(
        rules,
        trigger_event='PAYMENT_FAILED',
        entity_ref='INV-9001',
        payload={'invoice': {'total': 2500, 'retries': 2}},
        dry_run=True,
    )
    assert sim['evaluated_count'] == 1
    assert sim['matched_count'] == 1
    assert sim['executed_count'] == 0
    assert sim['stopped_early'] is True
    assert sim['stopped_by_rule_code'] == 'WFL-HIGH-PRIO-STOP'
    assert sim['matched_rules'][0]['status'] == 'DRY_RUN_MATCHED'
    assert sim['planned_actions'][0]['execution_mode'] == 'SIMULATED'


def test_validator_rejections_for_malformed_ast_and_actions():
    with pytest.raises(WorkflowRuleError):
        validate_rule_create_payload({
            'name': 'Bad path rule',
            'trigger_event': 'BOOKING_CREATED',
            'condition_tree': [{'field': 'booking.__globals__', 'op': 'eq', 'value': 'x'}],
            'action_steps': [{'action_type': 'TAG_ENTITY'}],
        })

    with pytest.raises(WorkflowRuleError):
        validate_rule_create_payload({
            'name': 'Bad numeric op',
            'trigger_event': 'BOOKING_CREATED',
            'condition_tree': [{'field': 'invoice.total', 'op': 'gt', 'value': 'not-a-number'}],
            'action_steps': [{'action_type': 'TAG_ENTITY'}],
        })

    with pytest.raises(WorkflowRuleError):
        validate_rule_create_payload({
            'name': 'Empty in list',
            'trigger_event': 'BOOKING_CREATED',
            'condition_tree': [{'field': 'booking.city', 'op': 'in', 'value': []}],
            'action_steps': [{'action_type': 'TAG_ENTITY'}],
        })

    with pytest.raises(WorkflowRuleError):
        validate_rule_create_payload({
            'name': 'No actions',
            'trigger_event': 'BOOKING_CREATED',
            'condition_tree': [],
            'action_steps': [],
        })

    with pytest.raises(WorkflowRuleError):
        validate_rule_update_payload({})

    with pytest.raises(WorkflowRuleError):
        validate_event_dispatch_payload({
            'trigger_event': 'UNKNOWN_EVENT',
            'entity_ref': 'BKG-1',
            'payload': {},
        })
