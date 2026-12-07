"""
FIXCONNECT - Multi-Party Escrow Settlements Service Layer
"""

from datetime import date, datetime, timedelta, timezone
import uuid

from backend.extensions import db
from backend.domains.escrow_settlements.models import (
    SplitPayoutInstruction,
    SettlementBatchRun,
    TechnicianHoldbackReserve,
    PayoutRetryQueueItem,
)
from backend.domains.escrow_settlements.validators import (
    SettlementNotFoundError,
    SettlementValidationError,
    validate_split_payload,
)
from backend.domains.escrow_settlements.settlement_engine import (
    compute_settlement_waterfall,
    generate_batch_utr_digest,
)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10].upper()}"


class EscrowSettlementService:

    @staticmethod
    def create_split_instruction(payload: dict) -> dict:
        clean = validate_split_payload(payload)
        waterfall = compute_settlement_waterfall(
            gross_collected_inr=clean['gross_collected_inr'],
            parts_supplier_split_inr=clean['parts_supplier_split_inr'],
            platform_commission_pct=clean['platform_commission_pct'],
            holdback_pct=clean['holdback_pct'],
            apply_tds=clean['apply_tds'],
        )
        inst = SplitPayoutInstruction(
            instruction_ref=_gen_ref('SPL'),
            booking_id=clean['booking_id'],
            technician_id=clean['technician_id'],
            gross_collected_inr=clean['gross_collected_inr'],
            platform_commission_inr=waterfall['platform_commission_inr'],
            gst_bucket_inr=waterfall['gst_bucket_inr'],
            parts_supplier_split_inr=waterfall['parts_supplier_split_inr'],
            tds_withheld_inr=waterfall['tds_withheld_inr'],
            holdback_reserve_inr=waterfall['holdback_reserve_inr'],
            technician_net_payout_inr=waterfall['technician_net_payout_inr'],
            status='PENDING_BATCH',
        )
        db.session.add(inst)
        db.session.flush()

        if waterfall['holdback_reserve_inr'] > 0.0:
            reserve = TechnicianHoldbackReserve(
                reserve_ref=_gen_ref('HLD'),
                technician_id=clean['technician_id'],
                instruction_id=inst.id,
                reserved_amount_inr=waterfall['holdback_reserve_inr'],
                release_eligible_date=(date.today() + timedelta(days=30)).isoformat(),
                status='HELD',
            )
            db.session.add(reserve)

        db.session.commit()
        return inst.to_dict()

    @staticmethod
    def run_settlement_batch(cycle: str = 'T_PLUS_2', admin_user_id: int | None = None) -> dict:
        pending = SplitPayoutInstruction.query.filter_by(status='PENDING_BATCH').all()
        if not pending:
            raise SettlementValidationError("No pending payout instructions ready for settlement")

        batch_code = _gen_ref('SETL')
        total_gross = round(sum(float(i.gross_collected_inr or 0.0) for i in pending), 2)
        total_payout = round(sum(float(i.technician_net_payout_inr or 0.0) for i in pending), 2)
        total_fee = round(sum(float(i.platform_commission_inr or 0.0) for i in pending), 2)
        utr = generate_batch_utr_digest(batch_code, [i.instruction_ref for i in pending], total_payout)

        batch = SettlementBatchRun(
            batch_code=batch_code,
            settlement_cycle=str(cycle or 'T_PLUS_2').upper()[:16],
            instruction_count=len(pending),
            total_gross_inr=total_gross,
            total_technician_payout_inr=total_payout,
            total_platform_fee_inr=total_fee,
            utr_digest=utr,
            status='DISBURSED',
            created_by_user_id=admin_user_id,
        )
        db.session.add(batch)
        db.session.flush()

        for inst in pending:
            inst.settlement_batch_id = batch.id
            inst.status = 'SETTLED'

        db.session.commit()
        return batch.to_dict()

    @staticmethod
    def release_holdback_reserve(reserve_id: int, action: str = 'RELEASE', note: str = '') -> dict:
        res = db.session.get(TechnicianHoldbackReserve, int(reserve_id))
        if not res:
            raise SettlementNotFoundError(f"Holdback reserve #{reserve_id} not found")
        if res.status != 'HELD':
            raise SettlementValidationError(f"Reserve already in {res.status} status")
        act = str(action or 'RELEASE').upper()
        if act not in {'RELEASE', 'FORFEIT'}:
            raise SettlementValidationError("action must be RELEASE or FORFEIT")

        res.status = 'RELEASED' if act == 'RELEASE' else 'FORFEITED'
        res.release_note = str(note or '').strip()[:255] or None
        db.session.commit()
        return res.to_dict()

    @staticmethod
    def queue_payout_retry(instruction_id: int, reason: str) -> dict:
        inst = db.session.get(SplitPayoutInstruction, int(instruction_id))
        if not inst:
            raise SettlementNotFoundError(f"Instruction #{instruction_id} not found")
        inst.status = 'RETRY_QUEUED'
        next_try = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        item = PayoutRetryQueueItem(
            retry_ref=_gen_ref('RTY'),
            instruction_id=inst.id,
            failure_reason=str(reason or 'Bank IMPS timeout')[:200],
            attempt_count=1,
            max_attempts=3,
            next_retry_at=next_try[:32],
            status='QUEUED',
        )
        db.session.add(item)
        db.session.commit()
        return item.to_dict()

    @staticmethod
    def advance_payout_retry(retry_id: int, succeeded: bool = True) -> dict:
        item = db.session.get(PayoutRetryQueueItem, int(retry_id))
        if not item:
            raise SettlementNotFoundError(f"Retry item #{retry_id} not found")
        inst = db.session.get(SplitPayoutInstruction, item.instruction_id)
        if succeeded:
            item.status = 'SUCCEEDED'
            if inst:
                inst.status = 'SETTLED'
        else:
            item.attempt_count += 1
            item.status = 'DEAD_LETTER' if item.attempt_count >= item.max_attempts else 'QUEUED'
        db.session.commit()
        return item.to_dict()

    @staticmethod
    def get_overview() -> dict:
        instructions = SplitPayoutInstruction.query.order_by(SplitPayoutInstruction.id.desc()).all()
        batches = SettlementBatchRun.query.order_by(SettlementBatchRun.id.desc()).all()
        reserves = TechnicianHoldbackReserve.query.filter_by(status='HELD').all()
        retries = PayoutRetryQueueItem.query.filter_by(status='QUEUED').all()
        return {
            'total_instructions': len(instructions),
            'pending_instructions': sum(1 for i in instructions if i.status == 'PENDING_BATCH'),
            'batches_disbursed': len(batches),
            'held_reserves_inr': round(sum(float(r.reserved_amount_inr or 0.0) for r in reserves), 2),
            'queued_retries': len(retries),
            'instructions': [i.to_dict() for i in instructions[:15]],
            'batches': [b.to_dict() for b in batches[:10]],
        }
