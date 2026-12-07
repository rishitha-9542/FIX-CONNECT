"""
FIXCONNECT - Escrow Custody Vault & Double-Entry Financial Ledger ORM Models
Persists locked customer escrow deposits, salted completion OTP hashes,
dispute holds, payout releases, refunds, and COA double-entry journal lines.
"""

import json
from datetime import datetime
from backend.extensions import db


class EscrowVault(db.Model):
    __tablename__ = 'escrow_vaults'

    booking_id = db.Column(db.String(40), primary_key=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    gross_amount = db.Column(db.Numeric(12, 2), nullable=False)
    taxable_base = db.Column(db.Numeric(12, 2), nullable=False)
    gst_collected = db.Column(db.Numeric(12, 2), nullable=False)
    platform_commission = db.Column(db.Numeric(12, 2), nullable=False)
    technician_gross = db.Column(db.Numeric(12, 2), nullable=False)
    tds_194c_withheld = db.Column(db.Numeric(12, 2), nullable=False)
    technician_net_payable = db.Column(db.Numeric(12, 2), nullable=False)
    payment_method = db.Column(db.String(50), nullable=False, default='UPI_SIMULATION')
    escrow_status = db.Column(db.String(40), nullable=False, default='FUNDS_LOCKED', index=True)
    handshake_otp_hash = db.Column(db.String(64), nullable=False)
    dispute_hold = db.Column(db.Boolean, nullable=False, default=False)
    dispute_reason = db.Column(db.Text)
    refund_reason = db.Column(db.Text)
    settlement_tx_id = db.Column(db.String(64))
    deposit_timestamp = db.Column(db.String(64), nullable=False)
    released_timestamp = db.Column(db.String(64))
    refunded_at = db.Column(db.String(64))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'booking_id': self.booking_id,
            'customer_id': self.customer_id,
            'technician_id': self.technician_id,
            'gross_amount': float(self.gross_amount or 0.0),
            'taxable_base': float(self.taxable_base or 0.0),
            'gst_collected': float(self.gst_collected or 0.0),
            'platform_commission': float(self.platform_commission or 0.0),
            'technician_gross': float(self.technician_gross or 0.0),
            'tds_194c_withheld': float(self.tds_194c_withheld or 0.0),
            'technician_net_payable': float(self.technician_net_payable or 0.0),
            'payment_method': self.payment_method,
            'escrow_status': self.escrow_status,
            'dispute_hold': bool(self.dispute_hold),
            'dispute_reason': self.dispute_reason,
            'refund_reason': self.refund_reason,
            'settlement_tx_id': self.settlement_tx_id,
            'deposit_timestamp': self.deposit_timestamp,
            'released_timestamp': self.released_timestamp,
            'refunded_at': self.refunded_at,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class EscrowLedgerEntry(db.Model):
    __tablename__ = 'escrow_ledger_entries'

    entry_id = db.Column(db.String(40), primary_key=True)
    reference_id = db.Column(db.String(80), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    total_amount = db.Column(db.Numeric(12, 2), nullable=False)
    debits_json = db.Column(db.Text, nullable=False, default='[]')
    credits_json = db.Column(db.Text, nullable=False, default='[]')
    timestamp = db.Column(db.String(64), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'entry_id': self.entry_id,
            'reference_id': self.reference_id,
            'description': self.description,
            'total_amount': float(self.total_amount or 0.0),
            'debits': json.loads(self.debits_json or '[]'),
            'credits': json.loads(self.credits_json or '[]'),
            'timestamp': self.timestamp,
        }
