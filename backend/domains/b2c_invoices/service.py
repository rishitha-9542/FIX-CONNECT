"""
FIXCONNECT - B2C Invoices Business Service
"""

import uuid

from backend.domains.b2c_invoices.models import (
    CustomerTaxInvoice,
    InvoiceCreditNote,
    InvoiceDeliveryLog,
    InvoiceLineItem,
)
from backend.domains.b2c_invoices.validators import InvoiceDomainError, compute_invoice_totals
from backend.extensions import db


class B2cInvoiceService:

    @staticmethod
    def get_overview() -> dict:
        invs = CustomerTaxInvoice.query.order_by(CustomerTaxInvoice.id.desc()).limit(50).all()
        notes = InvoiceCreditNote.query.order_by(InvoiceCreditNote.id.desc()).limit(50).all()
        return {
            'kpis': {
                'invoices_issued': len(invs),
                'total_billed_inr': round(sum(float(i.grand_total_inr) for i in invs), 2),
                'total_gst_inr': round(sum(float(i.cgst_inr) + float(i.sgst_inr) for i in invs), 2),
                'credit_notes_inr': round(sum(float(n.refund_amount_inr) for n in notes), 2),
            },
            'invoices': [i.to_dict() for i in invs],
            'credit_notes': [n.to_dict() for n in notes],
        }

    @staticmethod
    def generate_invoice(booking_id: int, customer_id: int, state_code: str, lines: list[dict]) -> dict:
        if booking_id <= 0 or customer_id <= 0:
            raise InvoiceDomainError("booking_id and customer_id must be positive", 400)
        calc = compute_invoice_totals(lines)
        inv = CustomerTaxInvoice(
            invoice_number=f"FC-INV-{uuid.uuid4().hex[:8].upper()}",
            booking_id=booking_id,
            customer_id=customer_id,
            place_of_supply_state=str(state_code or 'KA').upper()[:32],
            subtotal_inr=calc['subtotal_inr'],
            cgst_inr=calc['cgst_inr'],
            sgst_inr=calc['sgst_inr'],
            grand_total_inr=calc['grand_total_inr'],
            status='ISSUED',
        )
        db.session.add(inv)
        db.session.flush()
        saved_lines = []
        for item in calc['lines']:
            li = InvoiceLineItem(invoice_id=inv.id, **item)
            db.session.add(li)
            db.session.flush()
            saved_lines.append(li.to_dict())
        db.session.commit()
        return {'invoice': inv.to_dict(), 'lines': saved_lines}

    @staticmethod
    def issue_credit_note(invoice_id: int, refund_amount_inr: float, reason: str) -> dict:
        inv = db.session.get(CustomerTaxInvoice, invoice_id)
        if not inv:
            raise InvoiceDomainError("Invoice not found", 404)
        amt = float(refund_amount_inr)
        if amt <= 0 or amt > inv.grand_total_inr:
            raise InvoiceDomainError("Credit note refund must be within (0, grand_total_inr]", 422)
        cn = InvoiceCreditNote(
            credit_note_no=f"FC-CN-{uuid.uuid4().hex[:8].upper()}",
            invoice_id=inv.id,
            refund_amount_inr=round(amt, 2),
            reason=str(reason or 'Customer adjustment')[:160],
        )
        inv.status = 'CREDITED'
        db.session.add(cn)
        db.session.commit()
        return {'credit_note': cn.to_dict(), 'invoice': inv.to_dict()}

    @staticmethod
    def dispatch_invoice(invoice_id: int, channel: str, recipient: str) -> dict:
        inv = db.session.get(CustomerTaxInvoice, invoice_id)
        if not inv:
            raise InvoiceDomainError("Invoice not found", 404)
        if not str(recipient or '').strip():
            raise InvoiceDomainError("recipient is required", 400)
        log = InvoiceDeliveryLog(
            delivery_ref=f"DLV-{uuid.uuid4().hex[:10].upper()}",
            invoice_id=inv.id,
            channel=str(channel or 'EMAIL').upper()[:16],
            recipient=str(recipient).strip()[:100],
            status='SENT',
        )
        db.session.add(log)
        db.session.commit()
        return log.to_dict()
