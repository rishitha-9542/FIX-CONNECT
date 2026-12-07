"""
FIXCONNECT - Finance Reconciliation ORM Models
"""

from datetime import datetime, timezone
from decimal import Decimal
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


NOTE_TYPES = ('CREDIT_NOTE', 'DEBIT_NOTE')
NOTE_REASONS = (
    'SERVICE_DEFICIENCY',
    'PRICING_ERROR',
    'SLA_BREACH_CREDIT',
    'SALES_RETURN',
    'EXTRA_SCOPE_ADJUSTMENT',
)
NOTE_STATUSES = ('DRAFT', 'ISSUED', 'APPLIED', 'CANCELLED')
REFUND_RAILS = ('UPI_IMPS', 'NEFT_RTGS', 'GATEWAY_REVERSAL')
BATCH_STATUSES = ('PREPARED', 'APPROVED', 'DISBURSED', 'RECONCILED')
GATEWAYS = ('RAZORPAY', 'PAYU', 'CASHFREE', 'UPI_NPCI')
CHARGEBACK_STATUSES = ('OPEN', 'EVIDENCE_SUBMITTED', 'WON', 'LOST')
MATCH_STATUSES = ('AUTO_MATCHED', 'TOLERANCE_MATCHED', 'UNMATCHED', 'DISPUTED_EXCEPTION')


class CreditDebitNote(db.Model):
    __tablename__ = 'finance_credit_debit_notes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    note_number = db.Column(db.String(48), unique=True, nullable=False, index=True)
    note_type = db.Column(db.Enum(*NOTE_TYPES, name='finance_note_types'), nullable=False, index=True)
    reference_invoice_number = db.Column(db.String(60), nullable=False, index=True)
    booking_id = db.Column(db.String(40), nullable=True, index=True)
    customer_id = db.Column(db.Integer, nullable=True, index=True)
    counterparty_gstin = db.Column(db.String(15), nullable=True)
    is_intrastate = db.Column(db.Boolean, nullable=False, default=True)
    reason_code = db.Column(db.Enum(*NOTE_REASONS, name='finance_note_reasons'), nullable=False)
    taxable_adjustment = db.Column(db.Numeric(12, 2), nullable=False)
    cgst_adjustment = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    sgst_adjustment = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    igst_adjustment = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    total_note_amount = db.Column(db.Numeric(12, 2), nullable=False)
    status = db.Column(db.Enum(*NOTE_STATUSES, name='finance_note_statuses'), nullable=False, default='ISSUED', index=True)
    issued_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    issued_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'note_number': self.note_number,
            'note_type': self.note_type,
            'reference_invoice_number': self.reference_invoice_number,
            'booking_id': self.booking_id,
            'customer_id': self.customer_id,
            'counterparty_gstin': self.counterparty_gstin,
            'is_intrastate': bool(self.is_intrastate),
            'reason_code': self.reason_code,
            'taxable_adjustment': float(self.taxable_adjustment or 0),
            'cgst_adjustment': float(self.cgst_adjustment or 0),
            'sgst_adjustment': float(self.sgst_adjustment or 0),
            'igst_adjustment': float(self.igst_adjustment or 0),
            'total_note_amount': float(self.total_note_amount or 0),
            'status': self.status,
            'issued_at': self.issued_at.isoformat() if self.issued_at else None,
        }


class RefundDisbursementBatch(db.Model):
    __tablename__ = 'finance_refund_batches'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    batch_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    payment_rail = db.Column(db.Enum(*REFUND_RAILS, name='finance_refund_rails'), nullable=False)
    item_count = db.Column(db.Integer, nullable=False, default=1)
    total_refund_amount = db.Column(db.Numeric(12, 2), nullable=False)
    status = db.Column(db.Enum(*BATCH_STATUSES, name='finance_batch_statuses'), nullable=False, default='PREPARED', index=True)
    bank_utr = db.Column(db.String(64), nullable=True)
    approved_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    disbursed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'batch_code': self.batch_code,
            'payment_rail': self.payment_rail,
            'item_count': self.item_count,
            'total_refund_amount': float(self.total_refund_amount or 0),
            'status': self.status,
            'bank_utr': self.bank_utr,
            'disbursed_at': self.disbursed_at.isoformat() if self.disbursed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class GatewayChargebackCase(db.Model):
    __tablename__ = 'finance_chargebacks'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    case_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    booking_id = db.Column(db.String(40), nullable=False, index=True)
    gateway_txn_id = db.Column(db.String(64), nullable=False, index=True)
    gateway_name = db.Column(db.Enum(*GATEWAYS, name='finance_gateways'), nullable=False)
    disputed_amount = db.Column(db.Numeric(12, 2), nullable=False)
    reason_code = db.Column(db.String(60), nullable=False)
    evidence_due_date = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(db.Enum(*CHARGEBACK_STATUSES, name='finance_cb_statuses'), nullable=False, default='OPEN', index=True)
    representment_summary = db.Column(db.Text, nullable=True)
    loss_writeoff_amount = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    resolved_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'case_code': self.case_code,
            'booking_id': self.booking_id,
            'gateway_txn_id': self.gateway_txn_id,
            'gateway_name': self.gateway_name,
            'disputed_amount': float(self.disputed_amount or 0),
            'reason_code': self.reason_code,
            'evidence_due_date': self.evidence_due_date.isoformat() if self.evidence_due_date else None,
            'status': self.status,
            'representment_summary': self.representment_summary,
            'loss_writeoff_amount': float(self.loss_writeoff_amount or 0),
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class BankStatementMatch(db.Model):
    __tablename__ = 'finance_bank_statement_matches'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    statement_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    bank_account_code = db.Column(db.String(40), nullable=False, default='HDFC-ESCROW-01')
    txn_date = db.Column(db.Date, nullable=False, index=True)
    bank_amount = db.Column(db.Numeric(12, 2), nullable=False)
    ledger_reference_id = db.Column(db.String(64), nullable=False, index=True)
    ledger_amount = db.Column(db.Numeric(12, 2), nullable=False)
    variance_amount = db.Column(db.Numeric(12, 2), nullable=False)
    match_status = db.Column(db.Enum(*MATCH_STATUSES, name='finance_match_statuses'), nullable=False, index=True)
    notes = db.Column(db.Text, nullable=True)
    matched_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'statement_ref': self.statement_ref,
            'bank_account_code': self.bank_account_code,
            'txn_date': self.txn_date.isoformat() if self.txn_date else None,
            'bank_amount': float(self.bank_amount or 0),
            'ledger_reference_id': self.ledger_reference_id,
            'ledger_amount': float(self.ledger_amount or 0),
            'variance_amount': float(self.variance_amount or 0),
            'match_status': self.match_status,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
