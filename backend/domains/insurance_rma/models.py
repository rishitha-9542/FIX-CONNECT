"""
FIXCONNECT - Insurance Protection Plans & OEM RMA ORM Models
"""

from datetime import datetime, timezone
from decimal import Decimal
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


APPLIANCE_CATEGORIES = (
    'AC',
    'REFRIGERATOR',
    'WASHING_MACHINE',
    'TV',
    'MICROWAVE',
    'RO_PURIFIER',
    'LAPTOP',
    'GEYSER',
)
COVERAGE_TIERS = ('STANDARD_EXTENDED', 'COMPREHENSIVE_ADP', 'ZERO_DEP_VIP')
POLICY_STATUSES = ('ACTIVE', 'EXPIRED', 'CANCELLED', 'EXHAUSTED')
CLAIM_TYPES = (
    'MECHANICAL_BREAKDOWN',
    'ELECTRICAL_SURGE',
    'ACCIDENTAL_DAMAGE',
    'COMPRESSOR_FAILURE',
    'BOARD_REPLACEMENT',
)
CLAIM_STATUSES = (
    'SUBMITTED',
    'UNDER_REVIEW',
    'SURVEY_REQUIRED',
    'APPROVED',
    'REJECTED',
    'SETTLED',
)
RMA_FAULT_CODES = (
    'DOA_DEFECTIVE',
    'TRANSIT_DAMAGE',
    'EARLY_FAILURE_30D',
    'RECALLED_BATCH',
    'CORE_EXCHANGE',
)
RMA_STATUSES = (
    'INITIATED',
    'PICKUP_SCHEDULED',
    'IN_TRANSIT_TO_OEM',
    'OEM_INSPECTING',
    'APPROVED_CREDIT',
    'REJECTED_BY_OEM',
    'REPLACED',
)
SETTLEMENT_MODES = ('INVOICE_OFFSET', 'BANK_REMITTANCE', 'FREE_REPLACEMENT_STOCK')


class ProtectionPolicy(db.Model):
    __tablename__ = 'insurance_protection_policies'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    policy_number = db.Column(db.String(48), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    appliance_id = db.Column(db.Integer, nullable=True, index=True)
    appliance_category = db.Column(
        db.Enum(*APPLIANCE_CATEGORIES, name='ins_appliance_categories'),
        nullable=False,
        index=True,
    )
    brand_name = db.Column(db.String(80), nullable=False)
    model_number = db.Column(db.String(80), nullable=False)
    serial_number = db.Column(db.String(80), nullable=False, index=True)
    invoice_value = db.Column(db.Numeric(12, 2), nullable=False)
    purchase_date = db.Column(db.Date, nullable=False)
    coverage_tier = db.Column(db.Enum(*COVERAGE_TIERS, name='ins_coverage_tiers'), nullable=False, index=True)
    annual_premium = db.Column(db.Numeric(10, 2), nullable=False)
    coverage_limit = db.Column(db.Numeric(12, 2), nullable=False)
    utilized_coverage = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    deductible_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal('5.00'))
    waiting_period_days = db.Column(db.Integer, nullable=False, default=15)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.Enum(*POLICY_STATUSES, name='ins_policy_statuses'), nullable=False, default='ACTIVE', index=True)
    underwritten_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    claims = db.relationship('InsuranceClaim', backref='policy', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        remaining = max(Decimal('0.00'), Decimal(str(self.coverage_limit)) - Decimal(str(self.utilized_coverage or 0)))
        return {
            'id': self.id,
            'policy_number': self.policy_number,
            'customer_id': self.customer_id,
            'appliance_id': self.appliance_id,
            'appliance_category': self.appliance_category,
            'brand_name': self.brand_name,
            'model_number': self.model_number,
            'serial_number': self.serial_number,
            'invoice_value': float(self.invoice_value),
            'purchase_date': self.purchase_date.isoformat() if self.purchase_date else None,
            'coverage_tier': self.coverage_tier,
            'annual_premium': float(self.annual_premium),
            'coverage_limit': float(self.coverage_limit),
            'utilized_coverage': float(self.utilized_coverage or 0),
            'remaining_coverage': float(remaining),
            'deductible_pct': float(self.deductible_pct),
            'waiting_period_days': self.waiting_period_days,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'status': self.status,
            'underwritten_by_user_id': self.underwritten_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class InsuranceClaim(db.Model):
    __tablename__ = 'insurance_claims'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    claim_number = db.Column(db.String(48), unique=True, nullable=False, index=True)
    policy_id = db.Column(
        db.Integer,
        db.ForeignKey('insurance_protection_policies.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    customer_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    booking_id = db.Column(db.String(40), nullable=True, index=True)
    claim_type = db.Column(db.Enum(*CLAIM_TYPES, name='ins_claim_types'), nullable=False)
    incident_date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text, nullable=False)
    claimed_amount = db.Column(db.Numeric(12, 2), nullable=False)
    depreciation_deducted = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    deductible_amount = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    approved_payout = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    fraud_risk_score = db.Column(db.Float, nullable=False, default=0.0)
    adjudicator_notes = db.Column(db.Text, nullable=True)
    status = db.Column(db.Enum(*CLAIM_STATUSES, name='ins_claim_statuses'), nullable=False, default='SUBMITTED', index=True)
    adjudicated_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    adjudicated_at = db.Column(db.DateTime, nullable=True)
    settled_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'claim_number': self.claim_number,
            'policy_id': self.policy_id,
            'customer_id': self.customer_id,
            'booking_id': self.booking_id,
            'claim_type': self.claim_type,
            'incident_date': self.incident_date.isoformat() if self.incident_date else None,
            'description': self.description,
            'claimed_amount': float(self.claimed_amount),
            'depreciation_deducted': float(self.depreciation_deducted or 0),
            'deductible_amount': float(self.deductible_amount or 0),
            'approved_payout': float(self.approved_payout or 0),
            'fraud_risk_score': float(self.fraud_risk_score or 0.0),
            'adjudicator_notes': self.adjudicator_notes,
            'status': self.status,
            'adjudicated_by_user_id': self.adjudicated_by_user_id,
            'adjudicated_at': self.adjudicated_at.isoformat() if self.adjudicated_at else None,
            'settled_at': self.settled_at.isoformat() if self.settled_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class RMAReturnOrder(db.Model):
    __tablename__ = 'oem_rma_orders'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    rma_number = db.Column(db.String(48), unique=True, nullable=False, index=True)
    oem_vendor_name = db.Column(db.String(100), nullable=False, index=True)
    oem_ticket_ref = db.Column(db.String(64), nullable=True)
    booking_id = db.Column(db.String(40), nullable=True, index=True)
    spare_part_sku = db.Column(db.String(60), nullable=False, index=True)
    part_description = db.Column(db.String(180), nullable=False)
    serial_or_batch_code = db.Column(db.String(80), nullable=False)
    fault_code = db.Column(db.Enum(*RMA_FAULT_CODES, name='oem_rma_fault_codes'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_cost = db.Column(db.Numeric(10, 2), nullable=False)
    claim_value = db.Column(db.Numeric(12, 2), nullable=False)
    courier_awb = db.Column(db.String(64), nullable=True)
    return_status = db.Column(db.Enum(*RMA_STATUSES, name='oem_rma_statuses'), nullable=False, default='INITIATED', index=True)
    initiated_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    dispatched_at = db.Column(db.DateTime, nullable=True)
    oem_resolved_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    credit_notes = db.relationship('VendorRMACreditNote', backref='rma_order', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'rma_number': self.rma_number,
            'oem_vendor_name': self.oem_vendor_name,
            'oem_ticket_ref': self.oem_ticket_ref,
            'booking_id': self.booking_id,
            'spare_part_sku': self.spare_part_sku,
            'part_description': self.part_description,
            'serial_or_batch_code': self.serial_or_batch_code,
            'fault_code': self.fault_code,
            'quantity': self.quantity,
            'unit_cost': float(self.unit_cost),
            'claim_value': float(self.claim_value),
            'courier_awb': self.courier_awb,
            'return_status': self.return_status,
            'initiated_by_user_id': self.initiated_by_user_id,
            'dispatched_at': self.dispatched_at.isoformat() if self.dispatched_at else None,
            'oem_resolved_at': self.oem_resolved_at.isoformat() if self.oem_resolved_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class VendorRMACreditNote(db.Model):
    __tablename__ = 'oem_rma_credit_notes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    credit_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    rma_order_id = db.Column(
        db.Integer,
        db.ForeignKey('oem_rma_orders.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    oem_vendor_name = db.Column(db.String(100), nullable=False, index=True)
    credit_amount = db.Column(db.Numeric(12, 2), nullable=False)
    settlement_mode = db.Column(db.Enum(*SETTLEMENT_MODES, name='oem_rma_settlement_modes'), nullable=False)
    approved_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    credited_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'credit_ref': self.credit_ref,
            'rma_order_id': self.rma_order_id,
            'oem_vendor_name': self.oem_vendor_name,
            'credit_amount': float(self.credit_amount),
            'settlement_mode': self.settlement_mode,
            'approved_by_user_id': self.approved_by_user_id,
            'credited_at': self.credited_at.isoformat() if self.credited_at else None,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
