"""
FIXCONNECT - GST & TDS Challans ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class TdsChallanBatch(db.Model):
    __tablename__ = 'gtc_challan_batches'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    batch_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    fiscal_period = db.Column(db.String(16), nullable=False, index=True)
    section_code = db.Column(db.String(16), nullable=False)
    total_deducted_inr = db.Column(db.Float, nullable=False, default=0.0)
    bsr_code = db.Column(db.String(16), nullable=True)
    challan_cin = db.Column(db.String(32), nullable=True)
    status = db.Column(db.String(24), nullable=False, default='DRAFT', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'batch_ref': self.batch_ref,
            'fiscal_period': self.fiscal_period,
            'section_code': self.section_code,
            'total_deducted_inr': round(float(self.total_deducted_inr), 2),
            'bsr_code': self.bsr_code,
            'challan_cin': self.challan_cin,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class TdsTechnicianAllocation(db.Model):
    __tablename__ = 'gtc_tech_allocations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    alloc_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    batch_id = db.Column(
        db.Integer,
        db.ForeignKey('gtc_challan_batches.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    gross_payout_inr = db.Column(db.Float, nullable=False)
    tds_rate_pct = db.Column(db.Float, nullable=False)
    tds_amount_inr = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'alloc_ref': self.alloc_ref,
            'batch_id': self.batch_id,
            'technician_id': self.technician_id,
            'gross_payout_inr': round(float(self.gross_payout_inr), 2),
            'tds_rate_pct': round(float(self.tds_rate_pct), 2),
            'tds_amount_inr': round(float(self.tds_amount_inr), 2),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class Form16ACertificate(db.Model):
    __tablename__ = 'gtc_form16a_certs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    cert_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    batch_id = db.Column(
        db.Integer,
        db.ForeignKey('gtc_challan_batches.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    quarter_label = db.Column(db.String(16), nullable=False)
    is_downloadable = db.Column(db.Boolean, nullable=False, default=True)
    issued_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'cert_ref': self.cert_ref,
            'batch_id': self.batch_id,
            'technician_id': self.technician_id,
            'quarter_label': self.quarter_label,
            'is_downloadable': bool(self.is_downloadable),
            'issued_at': self.issued_at.isoformat() if self.issued_at else None,
        }


class GstCreditReconcileLog(db.Model):
    __tablename__ = 'gtc_gst_reconcile_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    log_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    batch_id = db.Column(
        db.Integer,
        db.ForeignKey('gtc_challan_batches.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    gstin = db.Column(db.String(20), nullable=False)
    itc_claimed_inr = db.Column(db.Float, nullable=False, default=0.0)
    matched = db.Column(db.Boolean, nullable=False, default=True)
    recorded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'log_ref': self.log_ref,
            'batch_id': self.batch_id,
            'gstin': self.gstin,
            'itc_claimed_inr': round(float(self.itc_claimed_inr), 2),
            'matched': bool(self.matched),
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
        }
