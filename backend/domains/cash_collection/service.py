"""
FIXCONNECT - COD Cash Collection Business Service
"""

import uuid

from backend.domains.cash_collection.cod_engine import evaluate_deposit_reconciliation
from backend.domains.cash_collection.models import (
    CodCollectionEntry,
    CodDepositBatch,
    CodShortfallAdjustment,
    TechnicianFloatLimit,
)
from backend.domains.cash_collection.validators import (
    VALID_DEPOSIT_CHANNELS,
    CashCollectionError,
    validate_collection_payload,
)
from backend.extensions import db


class CashCollectionService:

    @staticmethod
    def _get_or_init_limit(technician_id: int) -> TechnicianFloatLimit:
        lim = TechnicianFloatLimit.query.filter_by(technician_id=technician_id).first()
        if not lim:
            lim = TechnicianFloatLimit(technician_id=technician_id, max_cash_hold_inr=5000.0, current_cash_inr=0.0, dispatch_blocked=False)
            db.session.add(lim)
            db.session.flush()
        return lim

    @staticmethod
    def get_overview() -> dict:
        limits = TechnicianFloatLimit.query.order_by(TechnicianFloatLimit.current_cash_inr.desc()).all()
        entries = CodCollectionEntry.query.order_by(CodCollectionEntry.id.desc()).limit(50).all()
        batches = CodDepositBatch.query.order_by(CodDepositBatch.id.desc()).limit(50).all()
        return {
            'kpis': {
                'outstanding_cod_inr': round(sum(float(l.current_cash_inr) for l in limits), 2),
                'blocked_technicians': sum(1 for l in limits if l.dispatch_blocked),
                'collected_entries': len(entries),
                'discrepancy_batches': sum(1 for b in batches if b.verified_status == 'DISCREPANCY'),
            },
            'float_limits': [l.to_dict() for l in limits],
            'collections': [e.to_dict() for e in entries],
            'deposit_batches': [b.to_dict() for b in batches],
        }

    @staticmethod
    def configure_float_limit(technician_id: int, max_cash_hold_inr: float) -> dict:
        if technician_id <= 0 or float(max_cash_hold_inr) < 500:
            raise CashCollectionError("technician_id must be positive and max_cash_hold_inr >= 500", 400)
        lim = CashCollectionService._get_or_init_limit(technician_id)
        lim.max_cash_hold_inr = round(float(max_cash_hold_inr), 2)
        lim.dispatch_blocked = lim.current_cash_inr > lim.max_cash_hold_inr
        db.session.commit()
        return lim.to_dict()

    @staticmethod
    def record_cod_collection(payload: dict) -> dict:
        data = validate_collection_payload(payload)
        lim = CashCollectionService._get_or_init_limit(data['technician_id'])
        if lim.dispatch_blocked:
            raise CashCollectionError("Technician COD cash float exceeded; deposit required before new cash jobs", 422)

        entry = CodCollectionEntry(
            receipt_ref=f"COD-{uuid.uuid4().hex[:10].upper()}",
            booking_id=data['booking_id'],
            technician_id=data['technician_id'],
            amount_inr=data['amount_inr'],
            status='COLLECTED',
        )
        lim.current_cash_inr = round(float(lim.current_cash_inr) + float(data['amount_inr']), 2)
        lim.dispatch_blocked = lim.current_cash_inr >= lim.max_cash_hold_inr
        db.session.add(entry)
        db.session.commit()
        return {'entry': entry.to_dict(), 'float_limit': lim.to_dict()}

    @staticmethod
    def submit_deposit(technician_id: int, deposited_inr: float, channel: str = 'UPI_QR') -> dict:
        ch = str(channel or 'UPI_QR').upper().strip()
        if ch not in VALID_DEPOSIT_CHANNELS:
            raise CashCollectionError(f"Unsupported deposit channel '{ch}'", 400)
        lim = CashCollectionService._get_or_init_limit(technician_id)
        pending_entries = CodCollectionEntry.query.filter_by(technician_id=technician_id, status='COLLECTED').all()
        expected_inr = round(sum(float(e.amount_inr) for e in pending_entries), 2)
        if expected_inr <= 0:
            raise CashCollectionError("No pending COD cash collections to settle", 422)

        recon = evaluate_deposit_reconciliation(expected_inr, deposited_inr)
        batch = CodDepositBatch(
            batch_ref=f"DEP-{uuid.uuid4().hex[:10].upper()}",
            technician_id=technician_id,
            expected_inr=recon['expected_inr'],
            deposited_inr=recon['deposited_inr'],
            variance_inr=recon['variance_inr'],
            deposit_channel=ch,
            verified_status=recon['verified_status'],
        )
        db.session.add(batch)
        db.session.flush()

        for e in pending_entries:
            e.status = 'REMITTED'

        adj_dict = None
        if recon['shortfall_inr'] > 1.0:
            adj = CodShortfallAdjustment(
                adj_ref=f"SFA-{uuid.uuid4().hex[:10].upper()}",
                batch_id=batch.id,
                technician_id=technician_id,
                shortfall_inr=recon['shortfall_inr'],
                deducted_from_payout=True,
            )
            db.session.add(adj)
            db.session.flush()
            adj_dict = adj.to_dict()

        lim.current_cash_inr = 0.0
        lim.dispatch_blocked = False
        db.session.commit()
        return {'batch': batch.to_dict(), 'shortfall_adjustment': adj_dict, 'float_limit': lim.to_dict()}
