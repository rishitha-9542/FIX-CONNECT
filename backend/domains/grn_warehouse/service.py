"""
FIXCONNECT - GRN Receiving, Dock QC Inspection, Putaway & Variance Claims Service
"""

from datetime import datetime, timezone
from decimal import Decimal
import uuid
from typing import Any, Dict, List, Optional

from backend.extensions import db
from backend.domains.grn_warehouse.models import (
    DockQCInspection,
    GoodsReceiptNote,
    ReceiptVarianceClaim,
    WarehouseBinSlot,
)
from backend.domains.grn_warehouse.receiving_engine import (
    compute_aql_sample_size,
    compute_variance_amount,
    evaluate_dock_qc_lot,
)
from backend.domains.grn_warehouse.validators import (
    GRNWarehouseError,
    validate_bin_payload,
    validate_claim_status,
    validate_grn_payload,
    validate_qc_payload,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


class GRNWarehouseService:
    """Service layer managing warehouse bins, GRN dock receipt, AQL sampling, putaway & variance claims."""

    @staticmethod
    def create_bin(payload: Dict[str, Any]) -> Dict[str, Any]:
        clean = validate_bin_payload(payload)
        if WarehouseBinSlot.query.filter_by(bin_code=clean['bin_code']).first():
            raise GRNWarehouseError(f"Bin '{clean['bin_code']}' already exists", status_code=409)
        slot = WarehouseBinSlot(**clean)
        db.session.add(slot)
        db.session.commit()
        return slot.to_dict()

    @staticmethod
    def list_bins(*, zone_type: Optional[str] = None) -> List[Dict[str, Any]]:
        query = WarehouseBinSlot.query.filter_by(active=True)
        if zone_type:
            query = query.filter_by(zone_type=zone_type.upper())
        rows = query.order_by(WarehouseBinSlot.bin_code.asc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def create_grn(payload: Dict[str, Any], *, actor_user_id: int) -> Dict[str, Any]:
        clean = validate_grn_payload(payload)
        grn = GoodsReceiptNote(
            grn_number=_gen_ref('GRN'),
            po_reference=clean['po_reference'],
            vendor_name=clean['vendor_name'],
            invoice_number=clean['invoice_number'],
            sku=clean['sku'],
            part_description=clean['part_description'],
            expected_qty=clean['expected_qty'],
            received_qty=clean['received_qty'],
            unit_cost=clean['unit_cost'],
            warehouse_code=clean['warehouse_code'],
            status='DOCK_RECEIVED',
            received_by_user_id=actor_user_id,
        )
        db.session.add(grn)
        db.session.flush()

        # Automatically open shortage variance claim if received < expected
        shortage_claim = None
        if clean['received_qty'] < clean['expected_qty']:
            short_qty = clean['expected_qty'] - clean['received_qty']
            claim = ReceiptVarianceClaim(
                claim_ref=_gen_ref('VCL'),
                grn_id=grn.id,
                variance_type='SHORTAGE',
                discrepancy_qty=short_qty,
                claim_amount=compute_variance_amount(short_qty, clean['unit_cost']),
                status='RAISED',
                raised_by_user_id=actor_user_id,
            )
            db.session.add(claim)
            db.session.flush()
            shortage_claim = claim.to_dict()

        db.session.commit()
        return {'grn': grn.to_dict(), 'shortage_claim': shortage_claim}

    @staticmethod
    def inspect_grn_qc(grn_id: int, payload: Dict[str, Any], *, inspector_user_id: int) -> Dict[str, Any]:
        grn = db.session.get(GoodsReceiptNote, grn_id)
        if not grn:
            raise GRNWarehouseError("GRN not found", status_code=404)
        if grn.status not in ('DOCK_RECEIVED', 'QC_SAMPLING'):
            raise GRNWarehouseError(f"Cannot run dock QC on GRN in status {grn.status}", status_code=409)

        clean = validate_qc_payload(payload)
        sample_size = clean['sample_size'] or compute_aql_sample_size(grn.received_qty)
        qc_eval = evaluate_dock_qc_lot(
            received_qty=grn.received_qty,
            sample_size=sample_size,
            defects_found=clean['defects_found'],
            aql_threshold_pct=clean['aql_threshold_pct'],
        )

        target_bin = None
        if clean['target_bin_id'] is not None:
            target_bin = db.session.get(WarehouseBinSlot, clean['target_bin_id'])
            if not target_bin or not target_bin.active:
                raise GRNWarehouseError("Target warehouse bin not found", status_code=404)
            if qc_eval['accepted_qty'] > 0:
                available = target_bin.capacity_units - target_bin.occupied_units
                if qc_eval['accepted_qty'] > available:
                    raise GRNWarehouseError(
                        f"Bin {target_bin.bin_code} has capacity for only {available} units (need {qc_eval['accepted_qty']})",
                        status_code=409,
                    )

        inspection = DockQCInspection(
            inspection_ref=_gen_ref('DQC'),
            grn_id=grn.id,
            sample_size=qc_eval['sample_size'],
            defects_found=qc_eval['defects_found'],
            aql_threshold_pct=clean['aql_threshold_pct'],
            defect_rate_pct=qc_eval['defect_rate_pct'],
            lot_verdict=qc_eval['lot_verdict'],
            inspector_user_id=inspector_user_id,
            target_bin_id=target_bin.id if target_bin else None,
            notes=clean['notes'],
        )
        db.session.add(inspection)

        grn.accepted_qty = qc_eval['accepted_qty']
        grn.rejected_qty = qc_eval['rejected_qty']

        rejection_claim = None
        if qc_eval['rejected_qty'] > 0:
            claim = ReceiptVarianceClaim(
                claim_ref=_gen_ref('VCL'),
                grn_id=grn.id,
                variance_type='QUALITY_REJECTION',
                discrepancy_qty=qc_eval['rejected_qty'],
                claim_amount=compute_variance_amount(qc_eval['rejected_qty'], Decimal(str(grn.unit_cost))),
                status='RAISED',
                raised_by_user_id=inspector_user_id,
            )
            db.session.add(claim)
            db.session.flush()
            rejection_claim = claim.to_dict()

        if qc_eval['lot_verdict'] == 'FAIL_REJECT_LOT':
            grn.status = 'REJECTED_LOT'
            grn.completed_at = _utcnow()
        elif target_bin and qc_eval['accepted_qty'] > 0:
            target_bin.occupied_units += qc_eval['accepted_qty']
            grn.status = 'COMPLETED_PUTAWAY'
            grn.completed_at = _utcnow()
        else:
            grn.status = 'PUTAWAY_PARTIAL'

        db.session.commit()
        return {
            'grn': grn.to_dict(),
            'inspection': inspection.to_dict(),
            'rejection_claim': rejection_claim,
            'target_bin': target_bin.to_dict() if target_bin else None,
        }

    @staticmethod
    def putaway_to_bin(grn_id: int, *, bin_id: int) -> Dict[str, Any]:
        grn = db.session.get(GoodsReceiptNote, grn_id)
        if not grn:
            raise GRNWarehouseError("GRN not found", status_code=404)
        if grn.status != 'PUTAWAY_PARTIAL' or grn.accepted_qty <= 0:
            raise GRNWarehouseError(f"GRN must be PUTAWAY_PARTIAL with accepted_qty > 0 (status: {grn.status})", status_code=409)

        slot = db.session.get(WarehouseBinSlot, bin_id)
        if not slot or not slot.active:
            raise GRNWarehouseError("Active warehouse bin not found", status_code=404)
        available = slot.capacity_units - slot.occupied_units
        if grn.accepted_qty > available:
            raise GRNWarehouseError(
                f"Bin {slot.bin_code} has insufficient space ({available} available, need {grn.accepted_qty})",
                status_code=409,
            )

        slot.occupied_units += grn.accepted_qty
        grn.status = 'COMPLETED_PUTAWAY'
        grn.completed_at = _utcnow()
        db.session.commit()
        return {'grn': grn.to_dict(), 'bin': slot.to_dict()}

    @staticmethod
    def update_variance_claim(claim_id: int, *, status: str) -> Dict[str, Any]:
        claim = db.session.get(ReceiptVarianceClaim, claim_id)
        if not claim:
            raise GRNWarehouseError("Variance claim not found", status_code=404)
        clean_st = validate_claim_status(status)
        claim.status = clean_st
        if clean_st == 'CREDIT_SETTLED':
            claim.settled_at = _utcnow()
        db.session.commit()
        return claim.to_dict()

    @staticmethod
    def list_grns(*, status: Optional[str] = None) -> List[Dict[str, Any]]:
        query = GoodsReceiptNote.query
        if status:
            query = query.filter_by(status=status.upper())
        rows = query.order_by(GoodsReceiptNote.received_at.desc(), GoodsReceiptNote.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def list_variance_claims() -> List[Dict[str, Any]]:
        rows = ReceiptVarianceClaim.query.order_by(ReceiptVarianceClaim.raised_at.desc()).all()
        return [r.to_dict() for r in rows]
