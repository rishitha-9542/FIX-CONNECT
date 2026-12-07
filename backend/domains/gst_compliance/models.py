"""
FIXCONNECT - GST Tax Compliance ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class GstHsnSacCatalog(db.Model):
    __tablename__ = 'gc_hsn_sac_catalog'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    code = db.Column(db.String(16), nullable=False, unique=True, index=True)
    code_type = db.Column(db.String(8), nullable=False, default='SAC')  # SAC or HSN
    description = db.Column(db.String(200), nullable=False)
    gst_rate_pct = db.Column(db.Float, nullable=False, default=18.0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'code_type': self.code_type,
            'description': self.description,
            'gst_rate_pct': float(self.gst_rate_pct),
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class GstTaxInvoiceLedger(db.Model):
    __tablename__ = 'gc_tax_invoices'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    invoice_number = db.Column(db.String(48), nullable=False, unique=True, index=True)
    booking_id = db.Column(db.String(32), nullable=False, index=True)
    filing_period = db.Column(db.String(7), nullable=False, index=True)  # YYYY-MM
    supply_category = db.Column(db.String(16), nullable=False, default='B2C')  # B2B or B2C
    supplier_state_code = db.Column(db.String(2), nullable=False, default='37')
    recipient_state_code = db.Column(db.String(2), nullable=False, default='37')
    recipient_gstin = db.Column(db.String(15), nullable=True)
    hsn_sac_code = db.Column(db.String(16), nullable=False, default='998717')
    taxable_value_inr = db.Column(db.Numeric(12, 2), nullable=False)
    gst_rate_pct = db.Column(db.Float, nullable=False, default=18.0)
    cgst_inr = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    sgst_inr = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    igst_inr = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    total_invoice_inr = db.Column(db.Numeric(12, 2), nullable=False)
    irn_hash = db.Column(db.String(64), nullable=False, unique=True)
    signed_qr_payload = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(24), nullable=False, default='ISSUED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'invoice_number': self.invoice_number,
            'booking_id': self.booking_id,
            'filing_period': self.filing_period,
            'supply_category': self.supply_category,
            'supplier_state_code': self.supplier_state_code,
            'recipient_state_code': self.recipient_state_code,
            'recipient_gstin': self.recipient_gstin,
            'hsn_sac_code': self.hsn_sac_code,
            'taxable_value_inr': float(self.taxable_value_inr or 0.0),
            'gst_rate_pct': float(self.gst_rate_pct or 0.0),
            'cgst_inr': float(self.cgst_inr or 0.0),
            'sgst_inr': float(self.sgst_inr or 0.0),
            'igst_inr': float(self.igst_inr or 0.0),
            'total_invoice_inr': float(self.total_invoice_inr or 0.0),
            'irn_hash': self.irn_hash,
            'signed_qr_payload': self.signed_qr_payload,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class Gstr1FilingBatch(db.Model):
    __tablename__ = 'gc_gstr1_batches'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    batch_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    filing_period = db.Column(db.String(7), nullable=False, index=True)
    invoice_count = db.Column(db.Integer, nullable=False, default=0)
    b2b_count = db.Column(db.Integer, nullable=False, default=0)
    b2c_count = db.Column(db.Integer, nullable=False, default=0)
    total_taxable_inr = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    total_cgst_inr = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    total_sgst_inr = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    total_igst_inr = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    return_checksum = db.Column(db.String(64), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='COMPILED', index=True)
    created_by_user_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'batch_ref': self.batch_ref,
            'filing_period': self.filing_period,
            'invoice_count': self.invoice_count,
            'b2b_count': self.b2b_count,
            'b2c_count': self.b2c_count,
            'total_taxable_inr': float(self.total_taxable_inr or 0.0),
            'total_cgst_inr': float(self.total_cgst_inr or 0.0),
            'total_sgst_inr': float(self.total_sgst_inr or 0.0),
            'total_igst_inr': float(self.total_igst_inr or 0.0),
            'return_checksum': self.return_checksum,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class GstItcCreditAdjustment(db.Model):
    __tablename__ = 'gc_itc_adjustments'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    adjustment_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    filing_period = db.Column(db.String(7), nullable=False, index=True)
    vendor_gstin = db.Column(db.String(15), nullable=False)
    source_po_ref = db.Column(db.String(48), nullable=False)
    eligible_itc_inr = db.Column(db.Numeric(12, 2), nullable=False)
    adjustment_type = db.Column(db.String(24), nullable=False, default='INPUT_PARTS_CREDIT')
    status = db.Column(db.String(24), nullable=False, default='CLAIMED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'adjustment_ref': self.adjustment_ref,
            'filing_period': self.filing_period,
            'vendor_gstin': self.vendor_gstin,
            'source_po_ref': self.source_po_ref,
            'eligible_itc_inr': float(self.eligible_itc_inr or 0.0),
            'adjustment_type': self.adjustment_type,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
