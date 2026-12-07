"""
Unit tests for Service Checklists safety gate & validators (Domain 43).
"""

import pytest
from backend.domains.service_checklists.checklist_engine import evaluate_execution_gate
from backend.domains.service_checklists.validators import ChecklistDomainError, validate_template_payload


def test_safety_gate_blocks_critical_failure():
    gate = evaluate_execution_gate(
        total_steps=2,
        observations=[
            {'step_id': 1, 'passed': False},
            {'step_id': 2, 'passed': True},
        ],
        critical_step_ids={1},
    )
    assert gate['safety_passed'] is False
    assert gate['status'] == 'FAILED_SAFETY'

    ready = evaluate_execution_gate(
        total_steps=2,
        observations=[{'step_id': 1, 'passed': True}, {'step_id': 2, 'passed': True}],
        critical_step_ids={1},
    )
    assert ready['safety_passed'] is True
    assert ready['status'] == 'AWAITING_SIGNOFF'


def test_template_validator_rejects_bad_service_type():
    with pytest.raises(ChecklistDomainError):
        validate_template_payload({'device_category': 'AC', 'service_type': 'NOPE', 'title': 'Valid Title'})
