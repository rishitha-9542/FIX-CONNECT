"""
FIXCONNECT - Technician Incentives & Payroll ORM Models
Tables prefixed with `pay_` for incentive tiers, adjustment ledger entries, and monthly payout slips.
"""

from datetime import datetime, timezone
from decimal import Decimal
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


ADJUSTMENT_TYPES = (
    'SLA_STREAK_BONUS',
    'FTF_QUALITY_BONUS',
    'PENALTY_LATE_SLA',
    'TOOL_DAMAGE_RECOVERY',
)
BONUS_ADJUSTMENT_TYPES = ('SLA_STREAK_BONUS', 'FTF_QUALITY_BONUS')
DEDUCTION_ADJUSTMENT_TYPES = ('PENALTY_LATE_SLA', 'TOOL_DAMAGE_RECOVERY')
SLIP_STATUSES = ('DRAFT', 'APPROVED', 'PAID', 'VOIDED')


class IncentiveRuleTier(db.Model):
    __tablename__ = 'pay_incentive_tiers'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tier_code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    tier_name = db.Column(db.String(80), nullable=False)
    min_sla_pct = db.Column(db.Numeric(5, 2), nullable=False)
    min_jobs_completed = db.Column(db.Integer, nullable=False, default=1)
    bonus_per_job = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('0.00'))
    streak_multiplier_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal('0.00'))
    active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'tier_code': self.tier_code,
            'tier_name': self.tier_name,
            'min_sla_pct': float(self.min_sla_pct or 0),
            'min_jobs_completed': self.min_jobs_completed,
            'bonus_per_job': float(self.bonus_per_job or 0),
            'streak_multiplier_pct': float(self.streak_multiplier_pct or 0),
            'active': bool(self.active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class TechnicianAdjustmentEntry(db.Model):
    __tablename__ = 'pay_adjustment_entries'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    entry_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    technician_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    pay_month = db.Column(db.String(7), nullable=False, index=True)
    entry_type = db.Column(db.Enum(*ADJUSTMENT_TYPES, name='pay_adjustment_types'), nullable=False, index=True)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    description = db.Column(db.String(255), nullable=False)
    approved_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'entry_ref': self.entry_ref,
            'technician_id': self.technician_id,
            'pay_month': self.pay_month,
            'entry_type': self.entry_type,
            'is_deduction': self.entry_type in DEDUCTION_ADJUSTMENT_TYPES,
            'amount': float(self.amount or 0),
            'description': self.description,
            'approved_by_user_id': self.approved_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class MonthlyPayoutSlip(db.Model):
    __tablename__ = 'pay_monthly_slips'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    slip_number = db.Column(db.String(48), unique=True, nullable=False, index=True)
    technician_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    pay_month = db.Column(db.String(7), nullable=False, index=True)
    completed_jobs = db.Column(db.Integer, nullable=False, default=0)
    sla_compliance_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal('0.00'))
    base_payout = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    incentive_bonus_total = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    deductions_total = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    gross_payout = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    tds_194c_deducted = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    net_payable = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    tier_achieved = db.Column(db.String(32), nullable=False, default='NONE')
    status = db.Column(db.Enum(*SLIP_STATUSES, name='pay_slip_statuses'), nullable=False, default='DRAFT', index=True)
    utr_reference = db.Column(db.String(64), nullable=True)
    generated_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    paid_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'slip_number': self.slip_number,
            'technician_id': self.technician_id,
            'pay_month': self.pay_month,
            'completed_jobs': self.completed_jobs,
            'sla_compliance_pct': float(self.sla_compliance_pct or 0),
            'base_payout': float(self.base_payout or 0),
            'incentive_bonus_total': float(self.incentive_bonus_total or 0),
            'deductions_total': float(self.deductions_total or 0),
            'gross_payout': float(self.gross_payout or 0),
            'tds_194c_deducted': float(self.tds_194c_deducted or 0),
            'net_payable': float(self.net_payable or 0),
            'tier_achieved': self.tier_achieved,
            'status': self.status,
            'utr_reference': self.utr_reference,
            'generated_by_user_id': self.generated_by_user_id,
            'paid_at': self.paid_at.isoformat() if self.paid_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
