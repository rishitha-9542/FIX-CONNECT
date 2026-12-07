"""
FIXCONNECT - GST Compliance Service Layer
"""

import csv
import hashlib
import io
import uuid

from backend.extensions import db
from backend.domains.gst_compliance.models import (
    GstHsnSacCatalog,
    GstTaxInvoiceLedger,
    Gstr1FilingBatch,
    GstItcCreditAdjustment,
)
from backend.domains.gst_compliance.validators import (
    GstNotFoundError,
    GstValidationError,
    validate_gstin,
    validate_hsn_sac_payload,
    validate_invoice_payload,
    validate_period,
)
from backend.domains.gst_compliance.gst_filing_engine import (
    compute_net_tax_liability,
    generate_irn_and_qr,
    split_gst_components,
)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10].upper()}"


class GstComplianceService:

    @staticmethod
    def upsert_hsn_sac(payload: dict) -> dict:
        clean = validate_hsn_sac_payload(payload)
        existing = GstHsnSacCatalog.query.filter_by(code=clean['code']).first()
        if existing:
            existing.code_type = clean['code_type']
            existing.description = clean['description']
            existing.gst_rate_pct = clean['gst_rate_pct']
            db.session.commit()
            return existing.to_dict()

        entry = GstHsnSacCatalog(**clean)
        db.session.add(entry)
        db.session.commit()
        return entry.to_dict()

    @staticmethod
    def list_catalog() -> list[dict]:
        return [c.to_dict() for c in GstHsnSacCatalog.query.order_by(GstHsnSacCatalog.code.asc()).all()]

    @staticmethod
    def issue_tax_invoice(payload: dict) -> dict:
        clean = validate_invoice_payload(payload)
        tax = split_gst_components(
            clean['taxable_value_inr'],
            clean['gst_rate_pct'],
            clean['supplier_state_code'],
            clean['recipient_state_code'],
        )
        inv_no = _gen_ref('INVGST')
        irn, qr_payload = generate_irn_and_qr(
            inv_no,
            clean['filing_period'],
            clean['hsn_sac_code'],
            tax['total_invoice_inr'],
            clean['recipient_gstin'],
        )
        inv = GstTaxInvoiceLedger(
            invoice_number=inv_no,
            booking_id=clean['booking_id'],
            filing_period=clean['filing_period'],
            supply_category=clean['supply_category'],
            supplier_state_code=clean['supplier_state_code'],
            recipient_state_code=clean['recipient_state_code'],
            recipient_gstin=clean['recipient_gstin'],
            hsn_sac_code=clean['hsn_sac_code'],
            taxable_value_inr=clean['taxable_value_inr'],
            gst_rate_pct=clean['gst_rate_pct'],
            cgst_inr=tax['cgst_inr'],
            sgst_inr=tax['sgst_inr'],
            igst_inr=tax['igst_inr'],
            total_invoice_inr=tax['total_invoice_inr'],
            irn_hash=irn,
            signed_qr_payload=qr_payload,
            status='ISSUED',
        )
        db.session.add(inv)
        db.session.commit()
        return inv.to_dict()

    @staticmethod
    def cancel_tax_invoice(invoice_id: int) -> dict:
        inv = db.session.get(GstTaxInvoiceLedger, int(invoice_id))
        if not inv:
            raise GstNotFoundError(f"Tax invoice #{invoice_id} not found")
        if inv.status == 'CANCELLED':
            raise GstValidationError("Invoice is already cancelled")
        inv.status = 'CANCELLED'
        db.session.commit()
        return inv.to_dict()

    @staticmethod
    def list_invoices(filing_period: str | None = None, status: str | None = None) -> list[dict]:
        query = GstTaxInvoiceLedger.query
        if filing_period:
            query = query.filter_by(filing_period=validate_period(filing_period))
        if status:
            query = query.filter_by(status=status.strip().upper())
        return [i.to_dict() for i in query.order_by(GstTaxInvoiceLedger.id.desc()).all()]

    @staticmethod
    def compile_gstr1_batch(filing_period: str, user_id: int | None = None) -> dict:
        period = validate_period(filing_period)
        invoices = GstTaxInvoiceLedger.query.filter_by(filing_period=period, status='ISSUED').all()
        taxable = round(sum(float(i.taxable_value_inr or 0.0) for i in invoices), 2)
        cgst = round(sum(float(i.cgst_inr or 0.0) for i in invoices), 2)
        sgst = round(sum(float(i.sgst_inr or 0.0) for i in invoices), 2)
        igst = round(sum(float(i.igst_inr or 0.0) for i in invoices), 2)
        b2b = sum(1 for i in invoices if i.supply_category == 'B2B')
        b2c = len(invoices) - b2b

        digest_src = f"{period}|{len(invoices)}|{taxable:.2f}|{cgst:.2f}|{sgst:.2f}|{igst:.2f}"
        checksum = hashlib.sha256(digest_src.encode('utf-8')).hexdigest()

        batch = Gstr1FilingBatch(
            batch_ref=_gen_ref('GSTR1'),
            filing_period=period,
            invoice_count=len(invoices),
            b2b_count=b2b,
            b2c_count=b2c,
            total_taxable_inr=taxable,
            total_cgst_inr=cgst,
            total_sgst_inr=sgst,
            total_igst_inr=igst,
            return_checksum=checksum,
            status='COMPILED',
            created_by_user_id=user_id,
        )
        db.session.add(batch)
        db.session.commit()
        return batch.to_dict()

    @staticmethod
    def claim_itc_credit(payload: dict) -> dict:
        period = validate_period(payload.get('filing_period') or '2026-12')
        vendor_gstin = validate_gstin(payload.get('vendor_gstin'))
        source_po = str(payload.get('source_po_ref') or '').strip()
        if len(source_po) < 3:
            raise GstValidationError("source_po_ref is required")
        try:
            itc_amt = round(float(payload.get('eligible_itc_inr')), 2)
        except (TypeError, ValueError) as exc:
            raise GstValidationError("eligible_itc_inr must be numeric") from exc
        if itc_amt <= 0.0:
            raise GstValidationError("eligible_itc_inr must be positive")

        adj = GstItcCreditAdjustment(
            adjustment_ref=_gen_ref('ITC'),
            filing_period=period,
            vendor_gstin=vendor_gstin,
            source_po_ref=source_po[:48],
            eligible_itc_inr=itc_amt,
            adjustment_type=str(payload.get('adjustment_type') or 'INPUT_PARTS_CREDIT')[:24],
            status='CLAIMED',
        )
        db.session.add(adj)
        db.session.commit()
        return adj.to_dict()

    @staticmethod
    def get_compliance_overview(filing_period: str = '2026-12') -> dict:
        period = validate_period(filing_period)
        invoices = GstTaxInvoiceLedger.query.filter_by(filing_period=period, status='ISSUED').all()
        itcs = GstItcCreditAdjustment.query.filter_by(filing_period=period, status='CLAIMED').all()
        batches = Gstr1FilingBatch.query.filter_by(filing_period=period).order_by(Gstr1FilingBatch.id.desc()).all()

        out_cgst = round(sum(float(i.cgst_inr or 0.0) for i in invoices), 2)
        out_sgst = round(sum(float(i.sgst_inr or 0.0) for i in invoices), 2)
        out_igst = round(sum(float(i.igst_inr or 0.0) for i in invoices), 2)
        total_itc = round(sum(float(x.eligible_itc_inr or 0.0) for x in itcs), 2)
        liability = compute_net_tax_liability(out_cgst, out_sgst, out_igst, total_itc)

        return {
            'filing_period': period,
            'issued_invoices_count': len(invoices),
            'output_cgst_inr': out_cgst,
            'output_sgst_inr': out_sgst,
            'output_igst_inr': out_igst,
            'eligible_itc_inr': total_itc,
            **liability,
            'invoices': [i.to_dict() for i in invoices[:15]],
            'batches': [b.to_dict() for b in batches[:10]],
        }

    @staticmethod
    def export_gstr1_csv(filing_period: str | None = None) -> str:
        rows = GstComplianceService.list_invoices(filing_period=filing_period)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(['invoice_number', 'booking_id', 'filing_period', 'supply_category', 'hsn_sac_code', 'taxable_value_inr', 'cgst_inr', 'sgst_inr', 'igst_inr', 'total_invoice_inr', 'status'])
        for r in rows:
            writer.writerow([
                r['invoice_number'], r['booking_id'], r['filing_period'], r['supply_category'],
                r['hsn_sac_code'], r['taxable_value_inr'], r['cgst_inr'], r['sgst_inr'], r['igst_inr'], r['total_invoice_inr'], r['status'],
            ])
        return buf.getvalue()
