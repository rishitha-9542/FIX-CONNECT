"""
FIXCONNECT - Escalation Desk ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class GrievanceTicket(db.Model):
    __tablename__ = 'esc_grievance_tickets'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ticket_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    booking_id = db.Column(db.Integer, nullable=False, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    channel = db.Column(db.String(24), nullable=False, default='APP')
    severity = db.Column(db.String(8), nullable=False, default='P2', index=True)
    summary = db.Column(db.String(240), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='OPEN', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'ticket_ref': self.ticket_ref,
            'booking_id': self.booking_id,
            'customer_id': self.customer_id,
            'channel': self.channel,
            'severity': self.severity,
            'summary': self.summary,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class GoodwillCompensation(db.Model):
    __tablename__ = 'esc_goodwill_credits'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    voucher_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    ticket_id = db.Column(
        db.Integer,
        db.ForeignKey('esc_grievance_tickets.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    amount_inr = db.Column(db.Float, nullable=False)
    approved_by_admin_id = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'voucher_ref': self.voucher_ref,
            'ticket_id': self.ticket_id,
            'customer_id': self.customer_id,
            'amount_inr': round(float(self.amount_inr), 2),
            'approved_by_admin_id': self.approved_by_admin_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class GrievanceRootCause(db.Model):
    __tablename__ = 'esc_root_cause_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    rca_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    ticket_id = db.Column(
        db.Integer,
        db.ForeignKey('esc_grievance_tickets.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    category = db.Column(db.String(32), nullable=False, index=True)
    corrective_action = db.Column(db.String(240), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'rca_ref': self.rca_ref,
            'ticket_id': self.ticket_id,
            'category': self.category,
            'corrective_action': self.corrective_action,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class RegulatoryNoticeTracker(db.Model):
    __tablename__ = 'esc_regulatory_notices'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    notice_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    ticket_id = db.Column(
        db.Integer,
        db.ForeignKey('esc_grievance_tickets.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    authority_name = db.Column(db.String(80), nullable=False)
    response_due_date = db.Column(db.String(10), nullable=False)
    responded = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'notice_ref': self.notice_ref,
            'ticket_id': self.ticket_id,
            'authority_name': self.authority_name,
            'response_due_date': self.response_due_date,
            'responded': bool(self.responded),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
