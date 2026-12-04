"""
FIXCONNECT - Workflow Rules & Automation Engine ORM Models
Defines rule definitions and execution audit runs (`wfl_` tables).
"""

from datetime import datetime, timezone
import json
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


TRIGGER_EVENTS = (
    'BOOKING_CREATED',
    'ESTIMATE_SUBMITTED',
    'PAYMENT_FAILED',
    'WARRANTY_CLAIMED',
    'INVENTORY_LOW',
)

RUN_STATUSES = (
    'DRY_RUN_MATCHED',
    'EXECUTED',
    'SKIPPED_CONDITION',
    'FAILED',
)


class WorkflowRuleDefinition(db.Model):
    __tablename__ = 'wfl_rule_definitions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    rule_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    trigger_event = db.Column(
        db.Enum(*TRIGGER_EVENTS, name='wfl_trigger_events'),
        nullable=False,
        index=True,
    )
    priority = db.Column(db.Integer, nullable=False, default=100, index=True)
    condition_tree_json = db.Column(db.Text, nullable=False, default='[]')
    action_steps_json = db.Column(db.Text, nullable=False, default='[]')
    stop_on_match = db.Column(db.Boolean, nullable=False, default=False)
    dry_run_only = db.Column(db.Boolean, nullable=False, default=False)
    active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    execution_count = db.Column(db.Integer, nullable=False, default=0)
    created_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    runs = db.relationship(
        'WorkflowExecutionRun',
        backref='rule',
        lazy=True,
        cascade='all, delete-orphan',
    )

    def to_dict(self):
        return {
            'id': self.id,
            'rule_code': self.rule_code,
            'name': self.name,
            'trigger_event': self.trigger_event,
            'priority': self.priority,
            'condition_tree': json.loads(self.condition_tree_json or '[]'),
            'action_steps': json.loads(self.action_steps_json or '[]'),
            'stop_on_match': bool(self.stop_on_match),
            'dry_run_only': bool(self.dry_run_only),
            'active': bool(self.active),
            'execution_count': int(self.execution_count or 0),
            'created_by_user_id': self.created_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class WorkflowExecutionRun(db.Model):
    __tablename__ = 'wfl_execution_runs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    run_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    rule_id = db.Column(
        db.Integer,
        db.ForeignKey('wfl_rule_definitions.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    trigger_event = db.Column(
        db.Enum(*TRIGGER_EVENTS, name='wfl_run_trigger_events'),
        nullable=False,
        index=True,
    )
    entity_ref = db.Column(db.String(80), nullable=False, index=True)
    input_payload_json = db.Column(db.Text, nullable=False, default='{}')
    matched = db.Column(db.Boolean, nullable=False, default=False, index=True)
    dry_run = db.Column(db.Boolean, nullable=False, default=False, index=True)
    actions_dispatched_json = db.Column(db.Text, nullable=False, default='[]')
    status = db.Column(
        db.Enum(*RUN_STATUSES, name='wfl_run_statuses'),
        nullable=False,
        default='SKIPPED_CONDITION',
        index=True,
    )
    duration_ms = db.Column(db.Integer, nullable=False, default=0)
    executed_at = db.Column(db.DateTime, default=_utcnow, nullable=False, index=True)

    def to_dict(self):
        return {
            'id': self.id,
            'run_ref': self.run_ref,
            'rule_id': self.rule_id,
            'rule_code': self.rule.rule_code if self.rule else None,
            'rule_name': self.rule.name if self.rule else None,
            'trigger_event': self.trigger_event,
            'entity_ref': self.entity_ref,
            'input_payload': json.loads(self.input_payload_json or '{}'),
            'matched': bool(self.matched),
            'dry_run': bool(self.dry_run),
            'actions_dispatched': json.loads(self.actions_dispatched_json or '[]'),
            'status': self.status,
            'duration_ms': int(self.duration_ms or 0),
            'executed_at': self.executed_at.isoformat() if self.executed_at else None,
        }
