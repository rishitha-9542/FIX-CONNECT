"""
FIXCONNECT - API Webhook Dispatch ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class WebhookSubscriptionEndpoint(db.Model):
    __tablename__ = 'whk_endpoints'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    endpoint_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    partner_name = db.Column(db.String(80), nullable=False)
    target_url = db.Column(db.String(200), nullable=False)
    event_topic = db.Column(db.String(48), nullable=False, index=True)
    signing_secret = db.Column(db.String(64), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'endpoint_ref': self.endpoint_ref,
            'partner_name': self.partner_name,
            'target_url': self.target_url,
            'event_topic': self.event_topic,
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class WebhookDeliveryJob(db.Model):
    __tablename__ = 'whk_delivery_events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    delivery_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    endpoint_id = db.Column(
        db.Integer,
        db.ForeignKey('whk_endpoints.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    event_topic = db.Column(db.String(48), nullable=False)
    payload_json = db.Column(db.Text, nullable=False)
    hmac_signature = db.Column(db.String(80), nullable=False)
    attempt_count = db.Column(db.Integer, nullable=False, default=1)
    next_retry_seconds = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(24), nullable=False, default='DELIVERED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'delivery_ref': self.delivery_ref,
            'endpoint_id': self.endpoint_id,
            'event_topic': self.event_topic,
            'hmac_signature': self.hmac_signature,
            'attempt_count': self.attempt_count,
            'next_retry_seconds': self.next_retry_seconds,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class WebhookAttemptTrace(db.Model):
    __tablename__ = 'whk_attempt_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    trace_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    delivery_id = db.Column(
        db.Integer,
        db.ForeignKey('whk_delivery_events.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    http_status = db.Column(db.Integer, nullable=False)
    latency_ms = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'trace_ref': self.trace_ref,
            'delivery_id': self.delivery_id,
            'http_status': self.http_status,
            'latency_ms': self.latency_ms,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class WebhookReplayAudit(db.Model):
    __tablename__ = 'whk_replay_requests'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    replay_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    delivery_id = db.Column(
        db.Integer,
        db.ForeignKey('whk_delivery_events.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    requested_by_admin_id = db.Column(db.Integer, nullable=False)
    outcome = db.Column(db.String(32), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'replay_ref': self.replay_ref,
            'delivery_id': self.delivery_id,
            'requested_by_admin_id': self.requested_by_admin_id,
            'outcome': self.outcome,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
