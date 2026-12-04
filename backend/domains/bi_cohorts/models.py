"""
FIXCONNECT - Business Intelligence Cohort Retention, Margin Waterfalls & Unit Economics ORM Models
Tables prefixed with `bi_` for customer cohort LTV/CAC snapshots, category contribution waterfalls,
and technician unit economics payback tracking.
"""

from datetime import datetime, timezone
from decimal import Decimal

from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


ACQUISITION_CHANNELS = (
    'ORGANIC_SEARCH',
    'REFERRAL',
    'B2B_PARTNER',
    'PAID_ADS',
    'WALKIN',
)

APPLIANCE_CATEGORIES = (
    'AC',
    'REFRIGERATOR',
    'WASHING_MACHINE',
    'TV',
    'RO_PURIFIER',
    'MICROWAVE',
)

HEALTH_GRADES = ('SCALE_READY', 'HEALTHY', 'SUBOPTIMAL')


def _grade_ltv_cac(ratio: float) -> str:
    if ratio >= 3.0:
        return 'SCALE_READY'
    if ratio >= 1.5:
        return 'HEALTHY'
    return 'SUBOPTIMAL'


class CustomerCohortSnapshot(db.Model):
    __tablename__ = 'bi_customer_cohorts'
    __table_args__ = (
        db.UniqueConstraint(
            'cohort_month',
            'acquisition_channel',
            'month_offset',
            name='uq_bi_cohort_channel_offset',
        ),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    snapshot_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    cohort_month = db.Column(db.String(7), nullable=False, index=True)
    acquisition_channel = db.Column(
        db.Enum(*ACQUISITION_CHANNELS, name='bi_acquisition_channels'),
        nullable=False,
        index=True,
    )
    initial_customers = db.Column(db.Integer, nullable=False)
    month_offset = db.Column(db.Integer, nullable=False, index=True)
    retained_customers = db.Column(db.Integer, nullable=False)
    retention_rate_pct = db.Column(db.Float, nullable=False)
    cumulative_revenue_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    acquisition_spend_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    computed_ltv_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    computed_cac_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    ltv_cac_ratio = db.Column(db.Float, nullable=False, default=0.0)
    computed_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        ratio = round(float(self.ltv_cac_ratio or 0.0), 2)
        return {
            'id': self.id,
            'snapshot_ref': self.snapshot_ref,
            'cohort_month': self.cohort_month,
            'acquisition_channel': self.acquisition_channel,
            'initial_customers': self.initial_customers,
            'month_offset': self.month_offset,
            'retained_customers': self.retained_customers,
            'retention_rate_pct': round(float(self.retention_rate_pct or 0.0), 2),
            'cumulative_revenue_inr': float(self.cumulative_revenue_inr or 0),
            'acquisition_spend_inr': float(self.acquisition_spend_inr or 0),
            'computed_ltv_inr': float(self.computed_ltv_inr or 0),
            'computed_cac_inr': float(self.computed_cac_inr or 0),
            'ltv_cac_ratio': ratio,
            'health_grade': _grade_ltv_cac(ratio),
            'computed_at': self.computed_at.isoformat() if self.computed_at else None,
        }


class CategoryMarginWaterfall(db.Model):
    __tablename__ = 'bi_margin_waterfalls'
    __table_args__ = (
        db.UniqueConstraint(
            'period_month',
            'appliance_category',
            name='uq_bi_waterfall_period_category',
        ),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    waterfall_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    period_month = db.Column(db.String(7), nullable=False, index=True)
    appliance_category = db.Column(
        db.Enum(*APPLIANCE_CATEGORIES, name='bi_appliance_categories'),
        nullable=False,
        index=True,
    )
    gross_billed_inr = db.Column(db.Numeric(12, 2), nullable=False)
    discounts_refunds_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    net_revenue_inr = db.Column(db.Numeric(12, 2), nullable=False)
    parts_cogs_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    tech_payout_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    warranty_reserve_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    gateway_fees_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    contribution_margin_inr = db.Column(db.Numeric(12, 2), nullable=False)
    contribution_margin_pct = db.Column(db.Float, nullable=False)
    recorded_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'waterfall_ref': self.waterfall_ref,
            'period_month': self.period_month,
            'appliance_category': self.appliance_category,
            'gross_billed_inr': float(self.gross_billed_inr or 0),
            'discounts_refunds_inr': float(self.discounts_refunds_inr or 0),
            'net_revenue_inr': float(self.net_revenue_inr or 0),
            'parts_cogs_inr': float(self.parts_cogs_inr or 0),
            'tech_payout_inr': float(self.tech_payout_inr or 0),
            'warranty_reserve_inr': float(self.warranty_reserve_inr or 0),
            'gateway_fees_inr': float(self.gateway_fees_inr or 0),
            'contribution_margin_inr': float(self.contribution_margin_inr or 0),
            'contribution_margin_pct': round(float(self.contribution_margin_pct or 0.0), 2),
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
        }


class TechnicianUnitEconomics(db.Model):
    __tablename__ = 'bi_tech_economics'
    __table_args__ = (
        db.UniqueConstraint(
            'technician_id',
            'period_month',
            name='uq_bi_tech_econ_period',
        ),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    econ_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    technician_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    period_month = db.Column(db.String(7), nullable=False, index=True)
    jobs_completed = db.Column(db.Integer, nullable=False)
    gross_revenue_inr = db.Column(db.Numeric(12, 2), nullable=False)
    incentive_payout_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    rework_cost_inr = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('0.00'))
    net_margin_per_job_inr = db.Column(db.Numeric(10, 2), nullable=False)
    onboarding_cac_inr = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('0.00'))
    payback_months = db.Column(db.Float, nullable=False)
    computed_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    technician_user = db.relationship('User', foreign_keys=[technician_id], lazy='joined')

    def to_dict(self) -> dict:
        user_dict = self.technician_user.to_dict() if self.technician_user else {}
        return {
            'id': self.id,
            'econ_ref': self.econ_ref,
            'technician_id': self.technician_id,
            'technician_name': user_dict.get('name') or f"Technician #{self.technician_id}",
            'technician_email': user_dict.get('email'),
            'period_month': self.period_month,
            'jobs_completed': self.jobs_completed,
            'gross_revenue_inr': float(self.gross_revenue_inr or 0),
            'incentive_payout_inr': float(self.incentive_payout_inr or 0),
            'rework_cost_inr': float(self.rework_cost_inr or 0),
            'net_margin_per_job_inr': float(self.net_margin_per_job_inr or 0),
            'onboarding_cac_inr': float(self.onboarding_cac_inr or 0),
            'payback_months': round(float(self.payback_months or 0.0), 2),
            'computed_at': self.computed_at.isoformat() if self.computed_at else None,
        }
