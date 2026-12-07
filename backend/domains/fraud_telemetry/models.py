"""
FIXCONNECT - Fraud Telemetry ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class VelocityThresholdRule(db.Model):
    __tablename__ = 'frd_velocity_rules'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    rule_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    entity_scope = db.Column(db.String(24), nullable=False, index=True)
    metric_name = db.Column(db.String(64), nullable=False)
    max_events_per_hour = db.Column(db.Integer, nullable=False, default=5)
    risk_weight = db.Column(db.Float, nullable=False, default=25.0)
    action_on_breach = db.Column(db.String(24), nullable=False, default='FLAG')
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'rule_code': self.rule_code,
            'entity_scope': self.entity_scope,
            'metric_name': self.metric_name,
            'max_events_per_hour': self.max_events_per_hour,
            'risk_weight': round(float(self.risk_weight), 2),
            'action_on_breach': self.action_on_breach,
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class FraudAnomalySignal(db.Model):
    __tablename__ = 'frd_anomaly_signals'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    signal_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    entity_type = db.Column(db.String(24), nullable=False, index=True)
    entity_id = db.Column(db.Integer, nullable=False, index=True)
    signal_code = db.Column(db.String(48), nullable=False, index=True)
    severity_score = db.Column(db.Float, nullable=False)
    evidence_json = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(24), nullable=False, default='OPEN', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'signal_ref': self.signal_ref,
            'entity_type': self.entity_type,
            'entity_id': self.entity_id,
            'signal_code': self.signal_code,
            'severity_score': round(float(self.severity_score), 2),
            'evidence_json': self.evidence_json,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class DeviceFingerprintLedger(db.Model):
    __tablename__ = 'frd_device_fingerprints'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    fingerprint_hash = db.Column(db.String(64), nullable=False, unique=True, index=True)
    user_id = db.Column(db.Integer, nullable=False, index=True)
    ip_prefix = db.Column(db.String(48), nullable=False)
    user_agent_family = db.Column(db.String(48), nullable=False)
    is_blocked = db.Column(db.Boolean, nullable=False, default=False, index=True)
    seen_count = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'fingerprint_hash': self.fingerprint_hash,
            'user_id': self.user_id,
            'ip_prefix': self.ip_prefix,
            'user_agent_family': self.user_agent_family,
            'is_blocked': bool(self.is_blocked),
            'seen_count': self.seen_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class FraudPayoutHold(db.Model):
    __tablename__ = 'frd_payout_holds'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    hold_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    amount_inr = db.Column(db.Float, nullable=False)
    reason = db.Column(db.String(200), nullable=False)
    signal_id = db.Column(
        db.Integer,
        db.ForeignKey('frd_anomaly_signals.id', ondelete='SET NULL'),
        nullable=True,
    )
    status = db.Column(db.String(24), nullable=False, default='HELD', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'hold_ref': self.hold_ref,
            'technician_id': self.technician_id,
            'amount_inr': round(float(self.amount_inr), 2),
            'reason': self.reason,
            'signal_id': self.signal_id,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
