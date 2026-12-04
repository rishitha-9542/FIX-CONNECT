"""
FIXCONNECT - Complaint SLA Escalation Logs & Compensation Vouchers Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class ComplaintEscalationLog(db.Model):
    """Persists complaint SLA escalation transitions and automated sweep actions."""

    __tablename__ = 'complaint_escalation_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    complaint_id = db.Column(
        db.String(20),
        db.ForeignKey('complaints.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    from_level = db.Column(db.String(40), nullable=False, default='L1_SUPPORT_AGENT')
    to_level = db.Column(db.String(40), nullable=False)
    severity = db.Column(db.String(20), nullable=False, default='MEDIUM')
    sla_breached = db.Column(db.Boolean, nullable=False, default=False)
    reason = db.Column(db.Text, nullable=False)
    triggered_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
    )
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    complaint = db.relationship('Complaint', backref=db.backref('escalation_logs', lazy='dynamic'))
    triggered_by = db.relationship('User')

    def to_dict(self):
        return {
            'id': self.id,
            'complaint_id': self.complaint_id,
            'from_level': self.from_level,
            'to_level': self.to_level,
            'severity': self.severity,
            'sla_breached': self.sla_breached,
            'reason': self.reason,
            'triggered_by_user_id': self.triggered_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ComplaintCompensationVoucher(db.Model):
    """Persists SLA compensation vouchers issued during complaint resolution."""

    __tablename__ = 'complaint_compensation_vouchers'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    voucher_code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    complaint_id = db.Column(
        db.String(20),
        db.ForeignKey('complaints.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    customer_id = db.Column(
        db.Integer,
        db.ForeignKey('customers.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    tier = db.Column(db.String(64), nullable=False)
    voucher_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0.00)
    refund_percentage = db.Column(db.Integer, nullable=False, default=0)
    fee_waiver = db.Column(db.Boolean, nullable=False, default=False)
    status = db.Column(db.String(20), nullable=False, default='ISSUED', index=True)
    issued_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
    )
    issued_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    redeemed_at = db.Column(db.DateTime, nullable=True)

    complaint = db.relationship('Complaint', backref=db.backref('compensation_vouchers', lazy='dynamic'))
    customer = db.relationship('Customer')

    def to_dict(self):
        return {
            'id': self.id,
            'voucher_code': self.voucher_code,
            'complaint_id': self.complaint_id,
            'customer_id': self.customer_id,
            'tier': self.tier,
            'voucher_amount': float(self.voucher_amount or 0.0),
            'refund_percentage': self.refund_percentage,
            'fee_waiver': self.fee_waiver,
            'status': self.status,
            'issued_by_user_id': self.issued_by_user_id,
            'issued_at': self.issued_at.isoformat() if self.issued_at else None,
            'redeemed_at': self.redeemed_at.isoformat() if self.redeemed_at else None,
        }
