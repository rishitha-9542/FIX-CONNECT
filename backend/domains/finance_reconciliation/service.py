"""
FIXCONNECT - Finance Reconciliation Service Layer
"""

from datetime import datetime, timezone
from decimal import Decimal
import uuid

from backend.extensions import db
from backend.domains.finance_reconciliation.models import (
    BankStatementMatch,
    CreditDebitNote,
    GatewayChargebackCase,
    RefundDisbursementBatch,
)
from backend.domains.finance_reconciliation.recon_engine import (
    classify_bank_statement_match,
    compute_gst_note_amounts,
    compute_gstr3b_net_summary,
    export_reconciliation_csv,
)
from backend.domains.finance_reconciliation.validators import (
    FinanceNotFoundError,
    FinanceStateError,
    FinanceValidationError,
    GATEWAYS,
    NOTE_REASONS,
    NOTE_TYPES,
    REFUND_RAILS,
    parse_iso_date,
    parse_money,
    validate_batch_transition,
    validate_cb_transition,
    validate_enum,
    validate_optional_gstin,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class FinanceReconciliationService:
    """Service layer for GST credit/debit notes, refund disbursement batches, chargebacks, and bank matching."""

    @staticmethod
    def issue_note(payload: dict, actor_user_id: int | None = None) -> dict:
        if not isinstance(payload, dict):
            raise FinanceValidationError("JSON object required.")
        note_type = validate_enum(payload.get('note_type'), NOTE_TYPES, 'note_type')
        reason_code = validate_enum(payload.get('reason_code'), NOTE_REASONS, 'reason_code')
        ref_inv = str(payload.get('reference_invoice_number') or '').strip()
        if len(ref_inv) < 3:
            raise FinanceValidationError("reference_invoice_number is required.")

        taxable = parse_money(payload.get('taxable_adjustment'), 'taxable_adjustment', Decimal('1.00'))
        gst_rate = parse_money(payload.get('gst_rate_pct', '18.00'), 'gst_rate_pct')
        gstin = validate_optional_gstin(payload.get('counterparty_gstin'))
        is_intra = bool(payload.get('is_intrastate', True)) if not gstin else (gstin[:2] == '37')
        calc = compute_gst_note_amounts(taxable, gst_rate, is_intrastate=is_intra)

        prefix = 'CN' if note_type == 'CREDIT_NOTE' else 'DN'
        now = _utcnow()
        note = CreditDebitNote(
            note_number=f"{prefix}-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}",
            note_type=note_type,
            reference_invoice_number=ref_inv,
            booking_id=str(payload.get('booking_id') or '')[:40] or None,
            customer_id=payload.get('customer_id'),
            counterparty_gstin=gstin,
            is_intrastate=is_intra,
            reason_code=reason_code,
            taxable_adjustment=calc['taxable_adjustment'],
            cgst_adjustment=calc['cgst_adjustment'],
            sgst_adjustment=calc['sgst_adjustment'],
            igst_adjustment=calc['igst_adjustment'],
            total_note_amount=calc['total_note_amount'],
            status='ISSUED',
            issued_by_user_id=actor_user_id,
            issued_at=now,
        )
        db.session.add(note)
        db.session.commit()
        return note.to_dict()

    @staticmethod
    def list_notes(note_type: str | None = None) -> list[dict]:
        query = CreditDebitNote.query
        if note_type:
            query = query.filter_by(note_type=note_type.strip().upper())
        return [n.to_dict() for n in query.order_by(CreditDebitNote.id.desc()).all()]

    @staticmethod
    def create_refund_batch(payload: dict) -> dict:
        rail = validate_enum(payload.get('payment_rail'), REFUND_RAILS, 'payment_rail', default='UPI_IMPS')
        amt = parse_money(payload.get('total_refund_amount'), 'total_refund_amount', Decimal('1.00'))
        count = int(payload.get('item_count', 1))
        if count < 1:
            raise FinanceValidationError("item_count must be >= 1.")
        batch = RefundDisbursementBatch(
            batch_code=f"RFB-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}",
            payment_rail=rail,
            item_count=count,
            total_refund_amount=amt,
            status='PREPARED',
        )
        db.session.add(batch)
        db.session.commit()
        return batch.to_dict()

    @staticmethod
    def advance_refund_batch(batch_id: int, next_status: str, bank_utr: str | None = None, actor_user_id: int | None = None) -> dict:
        batch = db.session.get(RefundDisbursementBatch, batch_id)
        if not batch:
            raise FinanceNotFoundError(f"Refund batch {batch_id} not found.")
        target = validate_batch_transition(batch.status, next_status)
        if target == 'APPROVED':
            batch.approved_by_user_id = actor_user_id
        elif target == 'DISBURSED':
            utr = str(bank_utr or '').strip()
            if len(utr) < 6:
                raise FinanceValidationError("bank_utr (>=6 chars) required when marking batch DISBURSED.")
            batch.bank_utr = utr[:64]
            batch.disbursed_at = _utcnow()
        batch.status = target
        db.session.commit()
        return batch.to_dict()

    @staticmethod
    def list_refund_batches() -> list[dict]:
        return [b.to_dict() for b in RefundDisbursementBatch.query.order_by(RefundDisbursementBatch.id.desc()).all()]

    @staticmethod
    def open_chargeback(payload: dict) -> dict:
        booking_id = str(payload.get('booking_id') or '').strip()
        txn_id = str(payload.get('gateway_txn_id') or '').strip()
        reason = str(payload.get('reason_code') or '').strip()
        if not booking_id or not txn_id or not reason:
            raise FinanceValidationError("booking_id, gateway_txn_id, and reason_code are required.")
        gateway = validate_enum(payload.get('gateway_name'), GATEWAYS, 'gateway_name', default='RAZORPAY')
        amt = parse_money(payload.get('disputed_amount'), 'disputed_amount', Decimal('1.00'))
        due = parse_iso_date(payload.get('evidence_due_date'), 'evidence_due_date')
        case = GatewayChargebackCase(
            case_code=f"CB-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}",
            booking_id=booking_id,
            gateway_txn_id=txn_id,
            gateway_name=gateway,
            disputed_amount=amt,
            reason_code=reason,
            evidence_due_date=due,
            status='OPEN',
        )
        db.session.add(case)
        db.session.commit()
        return case.to_dict()

    @staticmethod
    def transition_chargeback(case_id: int, next_status: str, representment_summary: str | None = None) -> dict:
        case = db.session.get(GatewayChargebackCase, case_id)
        if not case:
            raise FinanceNotFoundError(f"Chargeback {case_id} not found.")
        target = validate_cb_transition(case.status, next_status)
        if target == 'EVIDENCE_SUBMITTED':
            if len(str(representment_summary or '').strip()) < 10:
                raise FinanceValidationError("representment_summary (>=10 chars) required.")
            case.representment_summary = str(representment_summary).strip()
        elif target in ('WON', 'LOST'):
            case.resolved_at = _utcnow()
            case.loss_writeoff_amount = case.disputed_amount if target == 'LOST' else Decimal('0.00')
        case.status = target
        db.session.commit()
        return case.to_dict()

    @staticmethod
    def list_chargebacks() -> list[dict]:
        return [c.to_dict() for c in GatewayChargebackCase.query.order_by(GatewayChargebackCase.id.desc()).all()]

    @staticmethod
    def match_bank_statement(payload: dict, actor_user_id: int | None = None) -> dict:
        ref = str(payload.get('statement_ref') or '').strip()
        ledger_ref = str(payload.get('ledger_reference_id') or '').strip()
        if not ref or not ledger_ref:
            raise FinanceValidationError("statement_ref and ledger_reference_id are required.")
        if BankStatementMatch.query.filter_by(statement_ref=ref).first():
            raise FinanceStateError(f"Statement ref '{ref}' already reconciled.")

        bank_amt = parse_money(payload.get('bank_amount'), 'bank_amount')
        ledger_amt = parse_money(payload.get('ledger_amount'), 'ledger_amount')
        txn_date = parse_iso_date(payload.get('txn_date'), 'txn_date')
        variance, status = classify_bank_statement_match(bank_amt, ledger_amt)

        row = BankStatementMatch(
            statement_ref=ref,
            bank_account_code=str(payload.get('bank_account_code') or 'HDFC-ESCROW-01')[:40],
            txn_date=txn_date,
            bank_amount=bank_amt,
            ledger_reference_id=ledger_ref,
            ledger_amount=ledger_amt,
            variance_amount=variance,
            match_status=status,
            notes=str(payload.get('notes') or '')[:500] or None,
            matched_by_user_id=actor_user_id,
        )
        db.session.add(row)
        db.session.commit()
        return row.to_dict()

    @staticmethod
    def gstr3b_summary(gross_output_gst_raw='0.00', eligible_itc_raw='0.00') -> dict:
        gross = parse_money(gross_output_gst_raw, 'gross_output_gst')
        itc = parse_money(eligible_itc_raw, 'eligible_purchase_itc')
        return compute_gstr3b_net_summary(gross, CreditDebitNote.query.all(), itc)

    @staticmethod
    def export_bank_matches_csv() -> str:
        return export_reconciliation_csv(BankStatementMatch.query.order_by(BankStatementMatch.id.asc()).all())
