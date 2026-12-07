"""
FIXCONNECT - Multi-Party Escrow Split Settlements ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class SplitPayoutInstruction(db.Model):
    __tablename__ = 'es_split_instructions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    instruction_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    booking_id = db.Column(db.String(32), nullable=False, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    gross_collected_inr = db.Column(db.Numeric(12, 2), nullable=False)
    platform_commission_inr = db.Column(db.Numeric(10, 2), nullable=False)
    gst_bucket_inr = db.Column(db.Numeric(10, 2), nullable=False)
    parts_supplier_split_inr = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    tds_withheld_inr = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    holdback_reserve_inr = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    technician_net_payout_inr = db.Column(db.Numeric(12, 2), nullable=False)
    settlement_batch_id = db.Column(db.Integer, db.ForeignKey('es_settlement_batches.id', ondelete='SET NULL'), nullable=True, index=True)
    status = db.Column(db.String(24), nullable=False, default='PENDING_BATCH', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'instruction_ref': self.instruction_ref,
            'booking_id': self.booking_id,
            'technician_id': self.technician_id,
            'gross_collected_inr': float(self.gross_collected_inr or 0.0),
            'platform_commission_inr': float(self.platform_commission_inr or 0.0),
            'gst_bucket_inr': float(self.gst_bucket_inr or 0.0),
            'parts_supplier_split_inr': float(self.parts_supplier_split_inr or 0.0),
            'tds_withheld_inr': float(self.tds_withheld_inr or 0.0),
            'holdback_reserve_inr': float(self.holdback_reserve_inr or 0.0),
            'technician_net_payout_inr': float(self.technician_net_payout_inr or 0.0),
            'settlement_batch_id': self.settlement_batch_id,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class SettlementBatchRun(db.Model):
    __tablename__ = 'es_settlement_batches'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    batch_code = db.Column(db.String(48), nullable=False, unique=True, index=True)
    settlement_cycle = db.Column(db.String(16), nullable=False, default='T_PLUS_2')
    instruction_count = db.Column(db.Integer, nullable=False, default=0)
    total_gross_inr = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    total_technician_payout_inr = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    total_platform_fee_inr = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    utr_digest = db.Column(db.String(64), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='DISBURSED', index=True)
    created_by_user_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'batch_code': self.batch_code,
            'settlement_cycle': self.settlement_cycle,
            'instruction_count': self.instruction_count,
            'total_gross_inr': float(self.total_gross_inr or 0.0),
            'total_technician_payout_inr': float(self.total_technician_payout_inr or 0.0),
            'total_platform_fee_inr': float(self.total_platform_fee_inr or 0.0),
            'utr_digest': self.utr_digest,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class TechnicianHoldbackReserve(db.Model):
    __tablename__ = 'es_holdback_reserves'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    reserve_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    instruction_id = db.Column(db.Integer, db.ForeignKey('es_split_instructions.id', ondelete='CASCADE'), nullable=False, index=True)
    reserved_amount_inr = db.Column(db.Numeric(10, 2), nullable=False)
    release_eligible_date = db.Column(db.String(10), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='HELD', index=True)  # HELD, RELEASED, FORFEITED
    release_note = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'reserve_ref': self.reserve_ref,
            'technician_id': self.technician_id,
            'instruction_id': self.instruction_id,
            'reserved_amount_inr': float(self.reserved_amount_inr or 0.0),
            'release_eligible_date': self.release_eligible_date,
            'status': self.status,
            'release_note': self.release_note,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class PayoutRetryQueueItem(db.Model):
    __tablename__ = 'es_payout_retries'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    retry_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    instruction_id = db.Column(db.Integer, db.ForeignKey('es_split_instructions.id', ondelete='CASCADE'), nullable=False, index=True)
    failure_reason = db.Column(db.String(200), nullable=False)
    attempt_count = db.Column(db.Integer, nullable=False, default=1)
    max_attempts = db.Column(db.Integer, nullable=False, default=3)
    next_retry_at = db.Column(db.String(32), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='QUEUED', index=True)  # QUEUED, SUCCEEDED, DEAD_LETTER
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'retry_ref': self.retry_ref,
            'instruction_id': self.instruction_id,
            'failure_reason': self.failure_reason,
            'attempt_count': self.attempt_count,
            'max_attempts': self.max_attempts,
            'next_retry_at': self.next_retry_at,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
