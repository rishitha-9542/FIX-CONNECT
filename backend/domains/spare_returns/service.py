"""
FIXCONNECT - Spare Returns Business Service
"""

import uuid

from backend.domains.spare_returns.models import (
    DefectiveVendorClaim,
    ReturnHubInspection,
    SpareReturnAuthorization,
    TechnicianCreditMemo,
)
from backend.domains.spare_returns.returns_engine import compute_credit_memo_amounts
from backend.domains.spare_returns.validators import VALID_GRADES, SpareReturnsError, validate_rma_payload
from backend.extensions import db


class SpareReturnsService:

    @staticmethod
    def get_overview() -> dict:
        rmas = SpareReturnAuthorization.query.order_by(SpareReturnAuthorization.id.desc()).limit(50).all()
        memos = TechnicianCreditMemo.query.order_by(TechnicianCreditMemo.id.desc()).limit(50).all()
        claims = DefectiveVendorClaim.query.order_by(DefectiveVendorClaim.id.desc()).limit(50).all()
        return {
            'kpis': {
                'total_rmas': len(rmas),
                'credited_rmas': sum(1 for r in rmas if r.status == 'CREDITED'),
                'net_credited_inr': round(sum(float(m.net_credit_inr) for m in memos), 2),
                'open_vendor_claims': sum(1 for c in claims if c.claim_status == 'OPEN'),
            },
            'rmas': [r.to_dict() for r in rmas],
            'credit_memos': [m.to_dict() for m in memos],
            'vendor_claims': [c.to_dict() for c in claims],
        }

    @staticmethod
    def create_rma(payload: dict) -> dict:
        data = validate_rma_payload(payload)
        rma = SpareReturnAuthorization(
            rma_ref=f"RMA-{uuid.uuid4().hex[:10].upper()}",
            technician_id=data['technician_id'],
            sku_code=data['sku_code'],
            qty_returned=data['qty_returned'],
            original_unit_cost_inr=data['original_unit_cost_inr'],
            return_reason=data['return_reason'],
            status='REQUESTED',
        )
        db.session.add(rma)
        db.session.commit()
        return rma.to_dict()

    @staticmethod
    def inspect_and_credit_rma(rma_id: int, condition_grade: str, inspector_id: int, vendor_name: str = 'Default Supplier') -> dict:
        rma = db.session.get(SpareReturnAuthorization, rma_id)
        if not rma:
            raise SpareReturnsError("RMA record not found", 404)
        if rma.status == 'CREDITED':
            raise SpareReturnsError("RMA already graded and credited", 422)
        grade = str(condition_grade or 'A_SEALED').upper().strip()
        if grade not in VALID_GRADES:
            raise SpareReturnsError(f"Unsupported condition_grade '{grade}'", 400)

        calc = compute_credit_memo_amounts(
            qty_returned=rma.qty_returned,
            unit_cost_inr=rma.original_unit_cost_inr,
            condition_grade=grade,
            return_reason=rma.return_reason,
        )

        insp = ReturnHubInspection(
            inspect_ref=f"INSP-{uuid.uuid4().hex[:10].upper()}",
            rma_id=rma.id,
            condition_grade=grade,
            restock_fee_pct=calc['restock_fee_pct'],
            inspector_id=inspector_id,
        )
        memo = TechnicianCreditMemo(
            memo_ref=f"CRM-{uuid.uuid4().hex[:10].upper()}",
            rma_id=rma.id,
            technician_id=rma.technician_id,
            gross_value_inr=calc['gross_value_inr'],
            restocking_fee_inr=calc['restocking_fee_inr'],
            net_credit_inr=calc['net_credit_inr'],
        )
        rma.status = 'CREDITED'
        db.session.add(insp)
        db.session.add(memo)

        claim_dict = None
        if rma.return_reason == 'DEFECTIVE_DOA':
            claim = DefectiveVendorClaim(
                claim_ref=f"VCLM-{uuid.uuid4().hex[:10].upper()}",
                sku_code=rma.sku_code,
                vendor_name=str(vendor_name)[:100],
                qty_defective=rma.qty_returned,
                claim_status='OPEN',
            )
            db.session.add(claim)
            db.session.flush()
            claim_dict = claim.to_dict()

        db.session.commit()
        return {
            'rma': rma.to_dict(),
            'inspection': insp.to_dict(),
            'credit_memo': memo.to_dict(),
            'vendor_claim': claim_dict,
        }
