"""
FIXCONNECT - Settlement Disputes ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class PayoutDisputeTicket(db.Model):
    __tablename__ = 'sdp_dispute_tickets'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ticket_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    booking_id = db.Column(db.Integer, nullable=False, index=True)
    dispute_category = db.Column(db.String(32), nullable=False, index=True)
    claimed_amount_inr = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(24), nullable=False, default='OPEN', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'ticket_ref': self.ticket_ref,
            'technician_id': self.technician_id,
            'booking_id': self.booking_id,
            'dispute_category': self.dispute_category,
            'claimed_amount_inr': round(float(self.claimed_amount_inr), 2),
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class DisputeEvidenceAttachment(db.Model):
    __tablename__ = 'sdp_evidence_items'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    evidence_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    ticket_id = db.Column(
        db.Integer,
        db.ForeignKey('sdp_dispute_tickets.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    evidence_type = db.Column(db.String(32), nullable=False)
    notes = db.Column(db.String(240), nullable=False)
    submitted_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'evidence_ref': self.evidence_ref,
            'ticket_id': self.ticket_id,
            'evidence_type': self.evidence_type,
            'notes': self.notes,
            'submitted_at': self.submitted_at.isoformat() if self.submitted_at else None,
        }


class SettlementAdjustmentEntry(db.Model):
    __tablename__ = 'sdp_ledger_adjustments'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    adj_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    ticket_id = db.Column(
        db.Integer,
        db.ForeignKey('sdp_dispute_tickets.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    direction = db.Column(db.String(24), nullable=False, default='CREDIT')
    amount_inr = db.Column(db.Float, nullable=False)
    approved_by_admin_id = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'adj_ref': self.adj_ref,
            'ticket_id': self.ticket_id,
            'technician_id': self.technician_id,
            'direction': self.direction,
            'amount_inr': round(float(self.amount_inr), 2),
            'approved_by_admin_id': self.approved_by_admin_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class DisputeAuditLog(db.Model):
    __tablename__ = 'sdp_payout_holds_log'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    audit_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    ticket_id = db.Column(
        db.Integer,
        db.ForeignKey('sdp_dispute_tickets.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    actor_role = db.Column(db.String(24), nullable=False)
    decision_note = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'audit_ref': self.audit_ref,
            'ticket_id': self.ticket_id,
            'actor_role': self.actor_role,
            'decision_note': self.decision_note,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
