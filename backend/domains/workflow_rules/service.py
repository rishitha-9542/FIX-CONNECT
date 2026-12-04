"""
FIXCONNECT - Workflow Rules Service
Manages rule CRUD, active toggling, dry-run simulation, live dispatch, and audit run history.
"""

from datetime import datetime, timezone
import json
import uuid
from typing import Any, Dict, List, Optional

from backend.extensions import db
from backend.domains.workflow_rules.models import (
    RUN_STATUSES,
    TRIGGER_EVENTS,
    WorkflowExecutionRun,
    WorkflowRuleDefinition,
)
from backend.domains.workflow_rules.rule_evaluator import evaluate_rules_batch
from backend.domains.workflow_rules.validators import (
    WorkflowRuleError,
    validate_event_dispatch_payload,
    validate_rule_create_payload,
    validate_rule_update_payload,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


class WorkflowRuleService:
    """Transactional service for workflow rule definitions and execution engine."""

    @staticmethod
    def create_rule(payload: Dict[str, Any], *, actor_user_id: Optional[int]) -> Dict[str, Any]:
        clean = validate_rule_create_payload(payload)
        rule_code = clean['rule_code'] or _gen_ref('WFL')

        existing = WorkflowRuleDefinition.query.filter_by(rule_code=rule_code).first()
        if existing:
            raise WorkflowRuleError(f"Rule code '{rule_code}' already exists", status_code=409)

        rule = WorkflowRuleDefinition(
            rule_code=rule_code,
            name=clean['name'],
            trigger_event=clean['trigger_event'],
            priority=clean['priority'],
            condition_tree_json=json.dumps(clean['condition_tree']),
            action_steps_json=json.dumps(clean['action_steps']),
            stop_on_match=clean['stop_on_match'],
            dry_run_only=clean['dry_run_only'],
            active=clean['active'],
            execution_count=0,
            created_by_user_id=actor_user_id,
        )
        db.session.add(rule)
        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def list_rules(
        *,
        trigger_event: Optional[str] = None,
        active_only: bool = False,
    ) -> List[Dict[str, Any]]:
        query = WorkflowRuleDefinition.query
        if trigger_event:
            ev = trigger_event.strip().upper()
            if ev not in TRIGGER_EVENTS:
                raise WorkflowRuleError(f"Invalid trigger_event '{ev}'")
            query = query.filter_by(trigger_event=ev)
        if active_only:
            query = query.filter_by(active=True)

        rows = query.order_by(
            WorkflowRuleDefinition.priority.asc(),
            WorkflowRuleDefinition.id.asc(),
        ).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_rule(rule_id: int) -> Dict[str, Any]:
        rule = db.session.get(WorkflowRuleDefinition, rule_id)
        if not rule:
            raise WorkflowRuleError("Workflow rule not found", status_code=404)
        return rule.to_dict()

    @staticmethod
    def update_rule(rule_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        rule = db.session.get(WorkflowRuleDefinition, rule_id)
        if not rule:
            raise WorkflowRuleError("Workflow rule not found", status_code=404)

        clean = validate_rule_update_payload(payload)
        if 'rule_code' in clean and clean['rule_code'] != rule.rule_code:
            conflict = WorkflowRuleDefinition.query.filter_by(rule_code=clean['rule_code']).first()
            if conflict:
                raise WorkflowRuleError(f"Rule code '{clean['rule_code']}' already exists", status_code=409)
            rule.rule_code = clean['rule_code']

        for attr in ('name', 'trigger_event', 'priority', 'stop_on_match', 'dry_run_only', 'active'):
            if attr in clean:
                setattr(rule, attr, clean[attr])

        if 'condition_tree' in clean:
            rule.condition_tree_json = json.dumps(clean['condition_tree'])
        if 'action_steps' in clean:
            rule.action_steps_json = json.dumps(clean['action_steps'])

        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def toggle_rule(rule_id: int, active: Optional[bool] = None) -> Dict[str, Any]:
        rule = db.session.get(WorkflowRuleDefinition, rule_id)
        if not rule:
            raise WorkflowRuleError("Workflow rule not found", status_code=404)

        if active is None:
            rule.active = not bool(rule.active)
        else:
            if not isinstance(active, bool):
                raise WorkflowRuleError("active must be a boolean")
            rule.active = active

        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def delete_rule(rule_id: int) -> Dict[str, Any]:
        rule = db.session.get(WorkflowRuleDefinition, rule_id)
        if not rule:
            raise WorkflowRuleError("Workflow rule not found", status_code=404)
        code = rule.rule_code
        db.session.delete(rule)
        db.session.commit()
        return {'deleted_id': rule_id, 'rule_code': code}

    @classmethod
    def _run_batch(cls, payload: Dict[str, Any], *, dry_run: bool) -> Dict[str, Any]:
        clean = validate_event_dispatch_payload(payload)
        rules = (
            WorkflowRuleDefinition.query
            .filter_by(trigger_event=clean['trigger_event'], active=True)
            .order_by(WorkflowRuleDefinition.priority.asc(), WorkflowRuleDefinition.id.asc())
            .all()
        )
        rules_by_id = {r.id: r for r in rules}

        batch = evaluate_rules_batch(
            rules,
            trigger_event=clean['trigger_event'],
            entity_ref=clean['entity_ref'],
            payload=clean['payload'],
            dry_run=dry_run,
        )

        created_runs: List[WorkflowExecutionRun] = []
        serialized_payload = json.dumps(clean['payload'])

        for ev in batch['evaluations']:
            rule_obj = rules_by_id[ev['rule_id']]
            dispatched_blob = (
                [{'error': ev['error']}] if ev['status'] == 'FAILED' else ev['actions']
            )
            run_row = WorkflowExecutionRun(
                run_ref=_gen_ref('RUN'),
                rule_id=rule_obj.id,
                trigger_event=clean['trigger_event'],
                entity_ref=clean['entity_ref'],
                input_payload_json=serialized_payload,
                matched=ev['matched'],
                dry_run=ev['dry_run'],
                actions_dispatched_json=json.dumps(dispatched_blob),
                status=ev['status'],
                duration_ms=ev['duration_ms'],
            )
            db.session.add(run_row)
            created_runs.append(run_row)

            # Only live EXECUTED runs mutate execution_count; dry-runs never increment it.
            if not dry_run and ev['status'] == 'EXECUTED':
                rule_obj.execution_count = int(rule_obj.execution_count or 0) + 1

        db.session.commit()

        return {
            'trigger_event': batch['trigger_event'],
            'entity_ref': batch['entity_ref'],
            'dry_run': batch['dry_run'],
            'evaluated_count': batch['evaluated_count'],
            'matched_count': batch['matched_count'],
            'executed_count': batch['executed_count'],
            'stopped_early': batch['stopped_early'],
            'stopped_by_rule_code': batch['stopped_by_rule_code'],
            'matched_rules': batch['matched_rules'],
            'planned_actions': batch['planned_actions'],
            'runs': [r.to_dict() for r in created_runs],
        }

    @classmethod
    def simulate_event(cls, payload: Dict[str, Any]) -> Dict[str, Any]:
        return cls._run_batch(payload, dry_run=True)

    @classmethod
    def dispatch_event(cls, payload: Dict[str, Any]) -> Dict[str, Any]:
        return cls._run_batch(payload, dry_run=False)

    @staticmethod
    def list_runs(
        *,
        rule_id: Optional[int] = None,
        trigger_event: Optional[str] = None,
        status: Optional[str] = None,
        dry_run: Optional[bool] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        query = WorkflowExecutionRun.query
        if rule_id is not None:
            query = query.filter_by(rule_id=rule_id)
        if trigger_event:
            ev = trigger_event.strip().upper()
            if ev not in TRIGGER_EVENTS:
                raise WorkflowRuleError(f"Invalid trigger_event '{ev}'")
            query = query.filter_by(trigger_event=ev)
        if status:
            st = status.strip().upper()
            if st not in RUN_STATUSES:
                raise WorkflowRuleError(f"Invalid status '{st}'")
            query = query.filter_by(status=st)
        if dry_run is not None:
            query = query.filter_by(dry_run=dry_run)

        capped_limit = max(1, min(int(limit or 100), 500))
        rows = (
            query.order_by(WorkflowExecutionRun.executed_at.desc(), WorkflowExecutionRun.id.desc())
            .limit(capped_limit)
            .all()
        )
        return [r.to_dict() for r in rows]
