"""
FIXCONNECT - Dispute Arbitration & Evidence ORM Models
Persists customer/technician disputes, attached evidence items, and mediation logs.
"""

from datetime import datetime, timezone
from backend.extensions import db


class Dispute(db.Model):
    __tablename__ = 'disputes'

    id = db.Column(db.String(32), primary_key=True)
    booking_id = db.Column(db.String(20), nullable=False, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    technician_id = db.Column(db.Integer, nullable=True, index=True)
    dispute_type = db.Column(db.String(50), nullable=False, default='POOR_REPAIR_QUALITY')
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False, default='')
    claimed_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0.00)
    severity = db.Column(db.String(20), nullable=False, default='MEDIUM')
    status = db.Column(db.String(30), nullable=False, default='FILED', index=True)
    sla_deadline = db.Column(db.String(64), nullable=False)

    # Settlement ruling fields
    settlement_decision = db.Column(db.String(64), nullable=True)
    refund_to_customer = db.Column(db.Numeric(10, 2), nullable=True)
    technician_penalty_deduction = db.Column(db.Integer, nullable=True)
    arbitration_notes = db.Column(db.Text, nullable=True)
    resolved_by_admin_id = db.Column(db.Integer, nullable=True)
    resolved_at = db.Column(db.String(64), nullable=True)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    evidence_items = db.relationship(
        'DisputeEvidence',
        backref='dispute',
        lazy='select',
        cascade='all, delete-orphan',
        order_by='DisputeEvidence.id.asc()'
    )
    messages = db.relationship(
        'DisputeMessage',
        backref='dispute',
        lazy='select',
        cascade='all, delete-orphan',
        order_by='DisputeMessage.id.asc()'
    )

    def settlement_dict(self) -> dict:
        if not self.settlement_decision:
            return {}
        return {
            'resolved_at': self.resolved_at,
            'arbitrator_id': self.resolved_by_admin_id,
            'decision': self.settlement_decision,
            'refund_to_customer': float(self.refund_to_customer or 0.0),
            'technician_penalty_deduction': int(self.technician_penalty_deduction or 0),
            'arbitration_notes': self.arbitration_notes or '',
            'is_closed': True,
        }

    def to_dict(self) -> dict:
        evidence_list = [ev.to_dict() for ev in self.evidence_items]
        msg_list = [m.to_dict() for m in self.messages]
        created_iso = (
            self.created_at.replace(tzinfo=timezone.utc).isoformat()
            if self.created_at and self.created_at.tzinfo is None
            else (self.created_at.isoformat() if self.created_at else None)
        )
        return {
            'dispute_id': self.id,
            'booking_id': self.booking_id,
            'customer_id': self.customer_id,
            'technician_id': self.technician_id,
            'dispute_type': self.dispute_type,
            'title': self.title,
            'description': self.description,
            'claimed_amount': float(self.claimed_amount or 0.0),
            'severity': self.severity,
            'status': self.status,
            'created_at': created_iso,
            'sla_deadline': self.sla_deadline,
            'evidence_count': len(evidence_list),
            'evidence': evidence_list,
            'messages_count': len(msg_list),
            'messages': msg_list,
            'settlement': self.settlement_dict(),
        }


class DisputeEvidence(db.Model):
    __tablename__ = 'dispute_evidence'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    dispute_id = db.Column(
        db.String(32),
        db.ForeignKey('disputes.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    evidence_code = db.Column(db.String(20), nullable=False)
    uploader_role = db.Column(db.String(20), nullable=False)
    uploader_id = db.Column(db.Integer, nullable=False)
    evidence_type = db.Column(db.String(30), nullable=False, default='PHOTO')
    title = db.Column(db.String(255), nullable=False)
    uri = db.Column(db.String(512), nullable=False)
    notes = db.Column(db.Text, nullable=False, default='')
    uploaded_at = db.Column(db.String(64), nullable=False)

    def to_dict(self) -> dict:
        return {
            'evidence_id': self.evidence_code,
            'uploader_role': self.uploader_role,
            'uploader_id': self.uploader_id,
            'evidence_type': self.evidence_type,
            'title': self.title,
            'uri': self.uri,
            'notes': self.notes,
            'uploaded_at': self.uploaded_at,
        }


class DisputeMessage(db.Model):
    __tablename__ = 'dispute_messages'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    dispute_id = db.Column(
        db.String(32),
        db.ForeignKey('disputes.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    message_code = db.Column(db.String(20), nullable=False)
    sender_role = db.Column(db.String(20), nullable=False)
    sender_id = db.Column(db.Integer, nullable=False)
    sender_name = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.String(64), nullable=False)

    def to_dict(self) -> dict:
        return {
            'message_id': self.message_code,
            'sender_role': self.sender_role,
            'sender_id': self.sender_id,
            'sender_name': self.sender_name,
            'message': self.message,
            'timestamp': self.created_at,
        }
