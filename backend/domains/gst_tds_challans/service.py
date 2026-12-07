"""
FIXCONNECT - GST & TDS Challans Service
"""

import uuid

from backend.domains.gst_tds_challans.models import (
    Form16ACertificate,
    GstCreditReconcileLog,
    TdsChallanBatch,
    TdsTechnicianAllocation,
)
from backend.domains.gst_tds_challans.validators import (
    TdsChallanError,
    validate_batch_payload,
    validate_deposit_codes,
)
from backend.extensions import db


class GstTdsChallanService:
    @staticmethod
    def create_batch(fiscal_period, section_code, technician_id, gross_payout_inr, tds_rate_pct=1.0):
        period, section, tds_amount = validate_batch_payload(
            fiscal_period,
            section_code,
            technician_id,
            gross_payout_inr,
            tds_rate_pct,
        )
        batch = TdsChallanBatch(
            batch_ref=f'TDS-{uuid.uuid4().hex[:8].upper()}',
            fiscal_period=period,
            section_code=section,
            total_deducted_inr=tds_amount,
            status='DRAFT',
        )
        db.session.add(batch)
        db.session.flush()

        alloc = TdsTechnicianAllocation(
            alloc_ref=f'TDSA-{uuid.uuid4().hex[:8].upper()}',
            batch_id=batch.id,
            technician_id=technician_id,
            gross_payout_inr=gross_payout_inr,
            tds_rate_pct=tds_rate_pct,
            tds_amount_inr=tds_amount,
        )
        db.session.add(alloc)
        db.session.commit()
        return {'batch': batch.to_dict(), 'allocation': alloc.to_dict()}

    @staticmethod
    def deposit_challan(batch_id, bsr_code, challan_cin, quarter_label='Q3', gstin='29AAACF1234A1Z5'):
        batch = db.session.get(TdsChallanBatch, batch_id)
        if not batch:
            raise TdsChallanError('TDS challan batch not found', status_code=404)
        bsr, cin = validate_deposit_codes(bsr_code, challan_cin)

        batch.bsr_code = bsr
        batch.challan_cin = cin
        batch.status = 'DEPOSITED'

        allocs = TdsTechnicianAllocation.query.filter_by(batch_id=batch.id).all()
        certs = []
        for alloc in allocs:
            cert = Form16ACertificate(
                cert_ref=f'F16A-{uuid.uuid4().hex[:8].upper()}',
                batch_id=batch.id,
                technician_id=alloc.technician_id,
                quarter_label=(quarter_label or 'Q3')[:16],
                is_downloadable=True,
            )
            db.session.add(cert)
            certs.append(cert)

        reconcile = GstCreditReconcileLog(
            log_ref=f'GSTR-{uuid.uuid4().hex[:8].upper()}',
            batch_id=batch.id,
            gstin=(gstin or '29AAACF1234A1Z5')[:20],
            itc_claimed_inr=round(batch.total_deducted_inr * 0.18, 2),
            matched=True,
        )
        db.session.add(reconcile)
        db.session.commit()
        return {
            'batch': batch.to_dict(),
            'certificates': [c.to_dict() for c in certs],
            'reconcile_log': reconcile.to_dict(),
        }

    @staticmethod
    def get_overview():
        batches = TdsChallanBatch.query.order_by(TdsChallanBatch.id.desc()).all()
        allocs = TdsTechnicianAllocation.query.order_by(TdsTechnicianAllocation.id.desc()).limit(50).all()
        certs = Form16ACertificate.query.order_by(Form16ACertificate.id.desc()).limit(50).all()
        return {
            'batches': [b.to_dict() for b in batches],
            'allocations': [a.to_dict() for a in allocs],
            'certificates': [c.to_dict() for c in certs],
        }
