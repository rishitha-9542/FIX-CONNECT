"""
FIXCONNECT - Operational SLA Monitor & Fraud Watchdog Persistence Models
"""

from datetime import datetime, timezone
import json
from backend.extensions import db


class SLAMonitorIncident(db.Model):
    """Persists technician arrival delays, SLA breaches, penalties, and customer credits."""

    __tablename__ = 'sla_monitor_incidents'

    id = db.Column(db.String(32), primary_key=True)
    booking_id = db.Column(db.String(20), nullable=False, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    breach_type = db.Column(db.String(40), nullable=False, default='LATE_ARRIVAL_15M')
    delay_minutes = db.Column(db.Integer, nullable=False, default=0)
    is_sla_breach = db.Column(db.Boolean, nullable=False, default=False, index=True)
    penalty_applied = db.Column(db.Integer, nullable=False, default=0)
    voucher_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0.00)
    reason = db.Column(db.Text, nullable=False, default='')
    status = db.Column(db.String(24), nullable=False, default='OPEN', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'incident_id': self.id,
            'booking_id': self.booking_id,
            'technician_id': self.technician_id,
            'customer_id': self.customer_id,
            'breach_type': self.breach_type,
            'delay_minutes': self.delay_minutes,
            'is_sla_breach': bool(self.is_sla_breach),
            'penalty_applied': self.penalty_applied,
            'customer_voucher_issued': float(self.voucher_amount or 0.0),
            'reason': self.reason,
            'status': self.status,
            'timestamp': self.created_at.isoformat() if self.created_at else None,
        }


class FraudWatchdogIncident(db.Model):
    """Persists marketplace fraud anomaly detections for admin review and escrow holds."""

    __tablename__ = 'fraud_watchdog_incidents'

    id = db.Column(db.String(32), primary_key=True)
    risk_level = db.Column(db.String(24), nullable=False, index=True)
    rule_triggered = db.Column(db.String(64), nullable=False, index=True)
    actor_id = db.Column(db.String(32), nullable=False)
    actor_role = db.Column(db.String(24), nullable=False, default='TECHNICIAN')
    booking_id = db.Column(db.String(20), nullable=True, index=True)
    action_taken = db.Column(db.String(64), nullable=False)
    details_json = db.Column(db.Text, nullable=False, default='{}')
    review_status = db.Column(db.String(24), nullable=False, default='OPEN', index=True)
    reviewed_by_admin_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        try:
            details = json.loads(self.details_json or '{}')
        except ValueError:
            details = {}
        return {
            'incident_id': self.id,
            'risk_level': self.risk_level,
            'rule_triggered': self.rule_triggered,
            'actor_id': self.actor_id,
            'actor_role': self.actor_role,
            'booking_id': self.booking_id,
            'action_taken': self.action_taken,
            'details': details,
            'review_status': self.review_status,
            'reviewed_by_admin_id': self.reviewed_by_admin_id,
            'timestamp': self.created_at.isoformat() if self.created_at else None,
        }
