"""
FIXCONNECT - Customer Chat Ops ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class CannedQuickReply(db.Model):
    __tablename__ = 'cco_canned_replies'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    reply_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    category = db.Column(db.String(32), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False)
    body_template = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'reply_code': self.reply_code,
            'category': self.category,
            'title': self.title,
            'body_template': self.body_template,
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class BookingChatThread(db.Model):
    __tablename__ = 'cco_support_threads'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    thread_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    booking_id = db.Column(db.Integer, nullable=False, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    assigned_agent_id = db.Column(db.Integer, nullable=True)
    priority = db.Column(db.String(16), nullable=False, default='NORMAL')
    status = db.Column(db.String(24), nullable=False, default='OPEN', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'thread_ref': self.thread_ref,
            'booking_id': self.booking_id,
            'customer_id': self.customer_id,
            'assigned_agent_id': self.assigned_agent_id,
            'priority': self.priority,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ThreadMessage(db.Model):
    __tablename__ = 'cco_thread_messages'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    message_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    thread_id = db.Column(
        db.Integer,
        db.ForeignKey('cco_support_threads.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    sender_role = db.Column(db.String(24), nullable=False)
    sender_id = db.Column(db.Integer, nullable=False)
    body_text = db.Column(db.Text, nullable=False)
    redacted_pii = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'message_ref': self.message_ref,
            'thread_id': self.thread_id,
            'sender_role': self.sender_role,
            'sender_id': self.sender_id,
            'body_text': self.body_text,
            'redacted_pii': bool(self.redacted_pii),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ChatSlaEscalation(db.Model):
    __tablename__ = 'cco_sla_escalations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    escalation_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    thread_id = db.Column(
        db.Integer,
        db.ForeignKey('cco_support_threads.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    trigger_reason = db.Column(db.String(160), nullable=False)
    escalated_to_role = db.Column(db.String(32), nullable=False, default='SUPERVISOR')
    acknowledged = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'escalation_ref': self.escalation_ref,
            'thread_id': self.thread_id,
            'trigger_reason': self.trigger_reason,
            'escalated_to_role': self.escalated_to_role,
            'acknowledged': bool(self.acknowledged),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
