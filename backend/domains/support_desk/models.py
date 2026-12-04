"""
FIXCONNECT - Support Desk ORM Models
Omnichannel Customer Support Helpdesk & Escalation Desk domain models.
"""

from datetime import datetime, timezone
import json
from backend.extensions import db


def utcnow_naive() -> datetime:
    """Returns current UTC timestamp as naive datetime for SQLAlchemy DateTime columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


REQUESTER_ROLES = ('CUSTOMER', 'TECHNICIAN')
SUPPORT_CHANNELS = ('WEB_PORTAL', 'IN_APP', 'EMAIL_GATEWAY', 'PHONE_IVR', 'WHATSAPP_SIM')
SUPPORT_CATEGORIES = ('BILLING', 'TECHNICAL', 'SAFETY', 'LOGISTICS', 'FRAUD', 'ACCOUNT', 'GENERAL')
SUPPORT_PRIORITIES = ('LOW', 'MEDIUM', 'HIGH', 'URGENT')
SUPPORT_STATUSES = (
    'OPEN',
    'TRIAGED',
    'IN_PROGRESS',
    'WAITING_ON_CUSTOMER',
    'ESCALATED',
    'RESOLVED',
    'CLOSED',
    'REOPENED',
)
MACRO_LANGUAGES = ('en', 'hi', 'te')


def _safe_json_loads(raw_value: str | None, default):
    if not raw_value:
        return default
    try:
        return json.loads(raw_value)
    except (TypeError, ValueError):
        return default


class SupportTicket(db.Model):
    __tablename__ = 'support_tickets'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ticket_number = db.Column(db.String(40), unique=True, nullable=False, index=True)
    requester_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    requester_role = db.Column(
        db.Enum(*REQUESTER_ROLES, name='support_requester_roles'),
        nullable=False,
        default='CUSTOMER',
    )
    booking_id = db.Column(db.String(40), nullable=True, index=True)
    channel = db.Column(
        db.Enum(*SUPPORT_CHANNELS, name='support_channels'),
        nullable=False,
        default='WEB_PORTAL',
    )
    category = db.Column(
        db.Enum(*SUPPORT_CATEGORIES, name='support_categories'),
        nullable=False,
        default='GENERAL',
        index=True,
    )
    queue_name = db.Column(db.String(40), nullable=False, default='GENERAL_SUPPORT', index=True)
    priority = db.Column(
        db.Enum(*SUPPORT_PRIORITIES, name='support_priorities'),
        nullable=False,
        default='MEDIUM',
        index=True,
    )
    subject = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(
        db.Enum(*SUPPORT_STATUSES, name='support_ticket_statuses'),
        nullable=False,
        default='OPEN',
        index=True,
    )
    assigned_agent_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    first_response_due_at = db.Column(db.DateTime, nullable=False)
    first_responded_at = db.Column(db.DateTime, nullable=True)
    resolution_due_at = db.Column(db.DateTime, nullable=False)
    resolved_at = db.Column(db.DateTime, nullable=True)
    sla_paused_at = db.Column(db.DateTime, nullable=True)
    sla_paused_seconds = db.Column(db.Integer, nullable=False, default=0)
    sla_breached = db.Column(db.Boolean, nullable=False, default=False, index=True)
    reopen_count = db.Column(db.Integer, nullable=False, default=0)
    csat_score = db.Column(db.Integer, nullable=True)
    csat_feedback = db.Column(db.Text, nullable=True)
    tags_json = db.Column(db.Text, nullable=False, default='[]')
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow_naive)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow_naive, onupdate=utcnow_naive)

    requester = db.relationship('User', foreign_keys=[requester_user_id], lazy='joined')
    assigned_agent = db.relationship('User', foreign_keys=[assigned_agent_user_id], lazy='joined')
    comments = db.relationship(
        'SupportTicketComment',
        backref='ticket',
        lazy='dynamic',
        cascade='all, delete-orphan',
        order_by='SupportTicketComment.created_at.asc()',
    )
    audit_events = db.relationship(
        'SupportTicketAuditEvent',
        backref='ticket',
        lazy='dynamic',
        cascade='all, delete-orphan',
        order_by='SupportTicketAuditEvent.created_at.asc()',
    )

    def to_dict(
        self,
        include_comments: bool = False,
        include_internal: bool = False,
        include_audit: bool = False,
    ) -> dict:
        data = {
            'id': self.id,
            'ticket_number': self.ticket_number,
            'requester_user_id': self.requester_user_id,
            'requester_email': self.requester.email if self.requester else None,
            'requester_role': self.requester_role,
            'booking_id': self.booking_id,
            'channel': self.channel,
            'category': self.category,
            'queue_name': self.queue_name,
            'priority': self.priority,
            'subject': self.subject,
            'description': self.description,
            'status': self.status,
            'assigned_agent_user_id': self.assigned_agent_user_id,
            'assigned_agent_email': self.assigned_agent.email if self.assigned_agent else None,
            'first_response_due_at': self.first_response_due_at.isoformat() if self.first_response_due_at else None,
            'first_responded_at': self.first_responded_at.isoformat() if self.first_responded_at else None,
            'resolution_due_at': self.resolution_due_at.isoformat() if self.resolution_due_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'sla_paused_at': self.sla_paused_at.isoformat() if self.sla_paused_at else None,
            'sla_paused_seconds': self.sla_paused_seconds,
            'sla_breached': bool(self.sla_breached),
            'reopen_count': self.reopen_count,
            'csat_score': self.csat_score,
            'csat_feedback': self.csat_feedback,
            'tags': _safe_json_loads(self.tags_json, []),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_comments:
            query = self.comments
            if not include_internal:
                query = query.filter_by(is_internal=False)
            data['comments'] = [c.to_dict() for c in query.all()]
        if include_audit:
            data['audit_events'] = [ev.to_dict() for ev in self.audit_events.all()]
        return data


class SupportTicketComment(db.Model):
    __tablename__ = 'support_ticket_comments'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ticket_id = db.Column(
        db.Integer,
        db.ForeignKey('support_tickets.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    author_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    author_role = db.Column(db.String(20), nullable=False)
    is_internal = db.Column(db.Boolean, nullable=False, default=False, index=True)
    body = db.Column(db.Text, nullable=False)
    attachment_meta_json = db.Column(db.Text, nullable=False, default='[]')
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow_naive)

    author = db.relationship('User', foreign_keys=[author_user_id], lazy='joined')

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'ticket_id': self.ticket_id,
            'author_user_id': self.author_user_id,
            'author_email': self.author.email if self.author else None,
            'author_role': self.author_role,
            'is_internal': bool(self.is_internal),
            'body': self.body,
            'attachments': _safe_json_loads(self.attachment_meta_json, []),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class SupportCannedResponse(db.Model):
    __tablename__ = 'support_canned_responses'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    macro_code = db.Column(db.String(64), unique=True, nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(40), nullable=False, index=True)
    language = db.Column(
        db.Enum(*MACRO_LANGUAGES, name='support_macro_languages'),
        nullable=False,
        default='en',
    )
    template_body = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    usage_count = db.Column(db.Integer, nullable=False, default=0)
    created_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow_naive)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'macro_code': self.macro_code,
            'title': self.title,
            'category': self.category,
            'language': self.language,
            'template_body': self.template_body,
            'is_active': bool(self.is_active),
            'usage_count': self.usage_count,
            'created_by_user_id': self.created_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class SupportTicketAuditEvent(db.Model):
    __tablename__ = 'support_ticket_audit_events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ticket_id = db.Column(
        db.Integer,
        db.ForeignKey('support_tickets.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    event_type = db.Column(db.String(60), nullable=False, index=True)
    old_value = db.Column(db.Text, nullable=True)
    new_value = db.Column(db.Text, nullable=True)
    actor_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow_naive)

    actor = db.relationship('User', foreign_keys=[actor_user_id], lazy='joined')

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'ticket_id': self.ticket_id,
            'event_type': self.event_type,
            'old_value': self.old_value,
            'new_value': self.new_value,
            'actor_user_id': self.actor_user_id,
            'actor_email': self.actor.email if self.actor else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
