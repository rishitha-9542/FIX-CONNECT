"""
FIXCONNECT - B2C Invoices ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class CustomerTaxInvoice(db.Model):
    __tablename__ = 'inv_customer_invoices'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    invoice_number = db.Column(db.String(48), nullable=False, unique=True, index=True)
    booking_id = db.Column(db.Integer, nullable=False, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    place_of_supply_state = db.Column(db.String(32), nullable=False, default='KA')
    subtotal_inr = db.Column(db.Float, nullable=False)
    cgst_inr = db.Column(db.Float, nullable=False)
    sgst_inr = db.Column(db.Float, nullable=False)
    grand_total_inr = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(24), nullable=False, default='ISSUED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'invoice_number': self.invoice_number,
            'booking_id': self.booking_id,
            'customer_id': self.customer_id,
            'place_of_supply_state': self.place_of_supply_state,
            'subtotal_inr': round(float(self.subtotal_inr), 2),
            'cgst_inr': round(float(self.cgst_inr), 2),
            'sgst_inr': round(float(self.sgst_inr), 2),
            'grand_total_inr': round(float(self.grand_total_inr), 2),
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class InvoiceLineItem(db.Model):
    __tablename__ = 'inv_invoice_lines'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    invoice_id = db.Column(
        db.Integer,
        db.ForeignKey('inv_customer_invoices.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    line_type = db.Column(db.String(24), nullable=False)
    description = db.Column(db.String(140), nullable=False)
    hsn_sac_code = db.Column(db.String(16), nullable=False, default='998729')
    qty = db.Column(db.Integer, nullable=False, default=1)
    unit_price_inr = db.Column(db.Float, nullable=False)
    tax_rate_pct = db.Column(db.Float, nullable=False, default=18.0)
    line_total_inr = db.Column(db.Float, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'invoice_id': self.invoice_id,
            'line_type': self.line_type,
            'description': self.description,
            'hsn_sac_code': self.hsn_sac_code,
            'qty': self.qty,
            'unit_price_inr': round(float(self.unit_price_inr), 2),
            'tax_rate_pct': round(float(self.tax_rate_pct), 2),
            'line_total_inr': round(float(self.line_total_inr), 2),
        }


class InvoiceCreditNote(db.Model):
    __tablename__ = 'inv_credit_notes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    credit_note_no = db.Column(db.String(48), nullable=False, unique=True, index=True)
    invoice_id = db.Column(
        db.Integer,
        db.ForeignKey('inv_customer_invoices.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    refund_amount_inr = db.Column(db.Float, nullable=False)
    reason = db.Column(db.String(160), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'credit_note_no': self.credit_note_no,
            'invoice_id': self.invoice_id,
            'refund_amount_inr': round(float(self.refund_amount_inr), 2),
            'reason': self.reason,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class InvoiceDeliveryLog(db.Model):
    __tablename__ = 'inv_dispatch_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    delivery_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    invoice_id = db.Column(
        db.Integer,
        db.ForeignKey('inv_customer_invoices.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    channel = db.Column(db.String(16), nullable=False, default='EMAIL')
    recipient = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='SENT')
    sent_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'delivery_ref': self.delivery_ref,
            'invoice_id': self.invoice_id,
            'channel': self.channel,
            'recipient': self.recipient,
            'status': self.status,
            'sent_at': self.sent_at.isoformat() if self.sent_at else None,
        }
