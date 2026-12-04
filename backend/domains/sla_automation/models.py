"""
FIXCONNECT - SLA Policy Automation, Escalation & Waiver ORM Models
Tables are strictly prefixed with `sla_` without colliding with `sla_monitor_incidents`.
"""

from datetime import datetime, timezone
from decimal import Decimal

from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


METRIC_TYPES = (
    'ARRIVAL_DELAY_MIN',
    'RESPONSE_WAIT_MIN',
    'REPAIR_DURATION_HRS',
    'DISPUTE_OPEN_HRS',
)
ESCALATION_TARGET_ROLES = (
    'HUB_SUPERVISOR',
    'OPS_MANAGER',
    'ONCALL_LEAD',
    'DIRECTOR',
)
TIER_LEVELS = ('L1_WARN', 'L2_BREACH', 'L3_CRITICAL_PAGE')
TARGET_CHANNELS = ('ONCALL_PAGER', 'HUB_ALERT', 'WEBHOOK', 'EXEC_SMS')
ESCALATION_STATUSES = ('OPEN', 'ACKNOWLEDGED', 'RESOLVED', 'WAIVED')
WAIVER_REASON_CODES = (
    'EXTREME_WEATHER',
    'CUSTOMER_RESCHEDULED',
    'PARTS_OEM_DELAY',
    'TRAFFIC_DISRUPTION',
)


class SlaPolicyRule(db.Model):
    """Configurable multi-tier SLA threshold & auto-escalation policy rule."""

    __tablename__ = 'sla_policy_rules'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    rule_code = db.Column(db.String(64), unique=True, nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    metric_type = db.Column(
        db.Enum(*METRIC_TYPES, name='sla_auto_metric_types'),
        nullable=False,
        index=True,
    )
    city_scope = db.Column(db.String(80), nullable=False, default='ALL', index=True)
    appliance_category_scope = db.Column(db.String(80), nullable=False, default='ALL', index=True)
    warn_threshold = db.Column(db.Float, nullable=False)
    breach_threshold = db.Column(db.Float, nullable=False)
    critical_threshold = db.Column(db.Float, nullable=False)
    escalation_target_role = db.Column(
        db.Enum(*ESCALATION_TARGET_ROLES, name='sla_auto_escalation_roles'),
        nullable=False,
        index=True,
    )
    auto_voucher_inr = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('0.00'))
    cooldown_minutes = db.Column(db.Integer, nullable=False, default=30)
    active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    escalations = db.relationship(
        'SlaEscalationEvent',
        backref='rule',
        lazy=True,
        cascade='all, delete-orphan',
        order_by='SlaEscalationEvent.triggered_at.desc()',
    )

    def to_dict(self):
        return {
            'id': self.id,
            'rule_code': self.rule_code,
            'name': self.name,
            'metric_type': self.metric_type,
            'city_scope': self.city_scope,
            'appliance_category_scope': self.appliance_category_scope,
            'warn_threshold': float(self.warn_threshold),
            'breach_threshold': float(self.breach_threshold),
            'critical_threshold': float(self.critical_threshold),
            'escalation_target_role': self.escalation_target_role,
            'auto_voucher_inr': float(self.auto_voucher_inr or Decimal('0.00')),
            'cooldown_minutes': int(self.cooldown_minutes or 30),
            'active': bool(self.active),
            'created_by_user_id': self.created_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class SlaEscalationEvent(db.Model):
    """Persists automated SLA escalation triggers across L1/L2/L3 tiers."""

    __tablename__ = 'sla_escalation_events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    escalation_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    rule_id = db.Column(
        db.Integer,
        db.ForeignKey('sla_policy_rules.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    booking_id = db.Column(db.String(32), nullable=False, index=True)
    technician_id = db.Column(db.Integer, nullable=True, index=True)
    observed_value = db.Column(db.Float, nullable=False)
    tier_triggered = db.Column(
        db.Enum(*TIER_LEVELS, name='sla_auto_tier_triggered'),
        nullable=False,
        index=True,
    )
    target_channel = db.Column(
        db.Enum(*TARGET_CHANNELS, name='sla_auto_target_channels'),
        nullable=False,
        index=True,
    )
    status = db.Column(
        db.Enum(*ESCALATION_STATUSES, name='sla_auto_escalation_statuses'),
        nullable=False,
        default='OPEN',
        index=True,
    )
    auto_voucher_issued_inr = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('0.00'))
    city_snapshot = db.Column(db.String(80), nullable=True)
    appliance_category_snapshot = db.Column(db.String(80), nullable=True)
    acknowledged_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    triggered_at = db.Column(db.DateTime, default=_utcnow, nullable=False, index=True)
    acknowledged_at = db.Column(db.DateTime, nullable=True)
    resolved_at = db.Column(db.DateTime, nullable=True)
    notes = db.Column(db.Text, nullable=True)

    waiver = db.relationship(
        'SlaBreachWaiver',
        backref='escalation',
        uselist=False,
        lazy=True,
        cascade='all, delete-orphan',
    )

    def to_dict(self, include_rule: bool = True, include_waiver: bool = True):
        payload = {
            'id': self.id,
            'escalation_ref': self.escalation_ref,
            'rule_id': self.rule_id,
            'booking_id': self.booking_id,
            'technician_id': self.technician_id,
            'observed_value': float(self.observed_value),
            'tier_triggered': self.tier_triggered,
            'target_channel': self.target_channel,
            'status': self.status,
            'auto_voucher_issued_inr': float(self.auto_voucher_issued_inr or Decimal('0.00')),
            'city_snapshot': self.city_snapshot,
            'appliance_category_snapshot': self.appliance_category_snapshot,
            'acknowledged_by_user_id': self.acknowledged_by_user_id,
            'triggered_at': self.triggered_at.isoformat() if self.triggered_at else None,
            'acknowledged_at': self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'notes': self.notes,
        }
        if include_rule and self.rule is not None:
            payload['rule_code'] = self.rule.rule_code
            payload['rule_name'] = self.rule.name
            payload['metric_type'] = self.rule.metric_type
            payload['escalation_target_role'] = self.rule.escalation_target_role
        if include_waiver:
            payload['waiver'] = self.waiver.to_dict() if self.waiver else None
        return payload


class SlaBreachWaiver(db.Model):
    """Formal exception waiver excusing an SLA escalation with audit rollback support."""

    __tablename__ = 'sla_breach_waivers'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    waiver_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    escalation_id = db.Column(
        db.Integer,
        db.ForeignKey('sla_escalation_events.id', ondelete='CASCADE'),
        unique=True,
        nullable=False,
        index=True,
    )
    reason_code = db.Column(
        db.Enum(*WAIVER_REASON_CODES, name='sla_auto_waiver_reasons'),
        nullable=False,
        index=True,
    )
    justification = db.Column(db.Text, nullable=False)
    prior_status = db.Column(db.String(24), nullable=False, default='OPEN')
    rolled_back = db.Column(db.Boolean, nullable=False, default=False, index=True)
    rolled_back_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
    )
    rolled_back_at = db.Column(db.DateTime, nullable=True)
    rollback_reason = db.Column(db.Text, nullable=True)
    approved_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    approved_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'waiver_ref': self.waiver_ref,
            'escalation_id': self.escalation_id,
            'reason_code': self.reason_code,
            'justification': self.justification,
            'prior_status': self.prior_status,
            'rolled_back': bool(self.rolled_back),
            'rolled_back_by_user_id': self.rolled_back_by_user_id,
            'rolled_back_at': self.rolled_back_at.isoformat() if self.rolled_back_at else None,
            'rollback_reason': self.rollback_reason,
            'approved_by_user_id': self.approved_by_user_id,
            'approved_at': self.approved_at.isoformat() if self.approved_at else None,
        }
