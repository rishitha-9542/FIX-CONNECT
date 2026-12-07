"""
FIXCONNECT - COD Cash Collection ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class TechnicianFloatLimit(db.Model):
    __tablename__ = 'cod_float_limits'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    technician_id = db.Column(db.Integer, nullable=False, unique=True, index=True)
    max_cash_hold_inr = db.Column(db.Float, nullable=False, default=5000.0)
    current_cash_inr = db.Column(db.Float, nullable=False, default=0.0)
    dispatch_blocked = db.Column(db.Boolean, nullable=False, default=False, index=True)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'technician_id': self.technician_id,
            'max_cash_hold_inr': round(float(self.max_cash_hold_inr), 2),
            'current_cash_inr': round(float(self.current_cash_inr), 2),
            'dispatch_blocked': bool(self.dispatch_blocked),
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class CodCollectionEntry(db.Model):
    __tablename__ = 'cod_collection_entries'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    receipt_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    booking_id = db.Column(db.Integer, nullable=False, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    amount_inr = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(24), nullable=False, default='COLLECTED', index=True)
    collected_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'receipt_ref': self.receipt_ref,
            'booking_id': self.booking_id,
            'technician_id': self.technician_id,
            'amount_inr': round(float(self.amount_inr), 2),
            'status': self.status,
            'collected_at': self.collected_at.isoformat() if self.collected_at else None,
        }


class CodDepositBatch(db.Model):
    __tablename__ = 'cod_deposit_batches'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    batch_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    expected_inr = db.Column(db.Float, nullable=False)
    deposited_inr = db.Column(db.Float, nullable=False)
    variance_inr = db.Column(db.Float, nullable=False)
    deposit_channel = db.Column(db.String(24), nullable=False, default='UPI_QR')
    verified_status = db.Column(db.String(24), nullable=False, default='PENDING', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'batch_ref': self.batch_ref,
            'technician_id': self.technician_id,
            'expected_inr': round(float(self.expected_inr), 2),
            'deposited_inr': round(float(self.deposited_inr), 2),
            'variance_inr': round(float(self.variance_inr), 2),
            'deposit_channel': self.deposit_channel,
            'verified_status': self.verified_status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class CodShortfallAdjustment(db.Model):
    __tablename__ = 'cod_shortfall_adjustments'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    adj_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    batch_id = db.Column(
        db.Integer,
        db.ForeignKey('cod_deposit_batches.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    shortfall_inr = db.Column(db.Float, nullable=False)
    deducted_from_payout = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'adj_ref': self.adj_ref,
            'batch_id': self.batch_id,
            'technician_id': self.technician_id,
            'shortfall_inr': round(float(self.shortfall_inr), 2),
            'deducted_from_payout': bool(self.deducted_from_payout),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
