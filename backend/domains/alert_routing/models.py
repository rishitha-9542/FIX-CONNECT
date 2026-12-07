"""
FIXCONNECT - Alert Routing ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class AlertRoutingPolicy(db.Model):
    __tablename__ = 'alr_routing_policies'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    policy_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    service_domain = db.Column(db.String(48), nullable=False, index=True)
    severity = db.Column(db.String(12), nullable=False, default='SEV2')
    primary_channel = db.Column(db.String(24), nullable=False, default='SLACK')
    ack_timeout_mins = db.Column(db.Integer, nullable=False, default=10)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'policy_code': self.policy_code,
            'service_domain': self.service_domain,
            'severity': self.severity,
            'primary_channel': self.primary_channel,
            'ack_timeout_mins': self.ack_timeout_mins,
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class OnCallShiftRoster(db.Model):
    __tablename__ = 'alr_oncall_shifts'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    shift_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    service_domain = db.Column(db.String(48), nullable=False, index=True)
    engineer_name = db.Column(db.String(80), nullable=False)
    engineer_contact = db.Column(db.String(80), nullable=False)
    shift_date = db.Column(db.String(10), nullable=False, index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            'id': self.id,
            'shift_ref': self.shift_ref,
            'service_domain': self.service_domain,
            'engineer_name': self.engineer_name,
            'engineer_contact': self.engineer_contact,
            'shift_date': self.shift_date,
            'is_active': bool(self.is_active),
        }


class OperationalIncident(db.Model):
    __tablename__ = 'alr_incidents'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    incident_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    policy_id = db.Column(
        db.Integer,
        db.ForeignKey('alr_routing_policies.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )
    summary = db.Column(db.String(200), nullable=False)
    severity = db.Column(db.String(12), nullable=False, index=True)
    assigned_engineer = db.Column(db.String(80), nullable=True)
    status = db.Column(db.String(24), nullable=False, default='TRIGGERED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'incident_ref': self.incident_ref,
            'policy_id': self.policy_id,
            'summary': self.summary,
            'severity': self.severity,
            'assigned_engineer': self.assigned_engineer,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class IncidentPageDelivery(db.Model):
    __tablename__ = 'alr_paging_deliveries'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    page_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    incident_id = db.Column(
        db.Integer,
        db.ForeignKey('alr_incidents.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    channel = db.Column(db.String(24), nullable=False)
    target = db.Column(db.String(80), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='SENT')
    sent_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'page_ref': self.page_ref,
            'incident_id': self.incident_id,
            'channel': self.channel,
            'target': self.target,
            'status': self.status,
            'sent_at': self.sent_at.isoformat() if self.sent_at else None,
        }
