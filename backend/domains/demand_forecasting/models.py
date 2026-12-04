"""
FIXCONNECT - Spare Parts Demand Forecasting & Auto-Replenishment ORM Models
"""

from datetime import datetime, timezone
from decimal import Decimal

from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


SEASONAL_CATEGORIES = (
    'AC_COOLING_COMPONENTS',
    'REFRIGERATOR_COMPONENTS',
    'WASHING_MACHINE_COMPONENTS',
)
ABC_CLASSES = ('A', 'B', 'C')
XYZ_CLASSES = ('X', 'Y', 'Z')
URGENCY_LEVELS = ('CRITICAL_STOCKOUT_RISK', 'REORDER_NOW', 'PLANNED')
PROPOSAL_STATUSES = ('PENDING_APPROVAL', 'APPROVED_FOR_PO', 'DISMISSED')


class SpareDemandProfile(db.Model):
    __tablename__ = 'fc_spare_demand_profiles'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    sku = db.Column(db.String(60), unique=True, nullable=False, index=True)
    part_name = db.Column(db.String(180), nullable=False)
    seasonal_category = db.Column(
        db.Enum(*SEASONAL_CATEGORIES, name='fc_seasonal_categories'),
        nullable=False,
        index=True,
    )
    warehouse_code = db.Column(db.String(32), nullable=False, default='VJA-HUB-01', index=True)

    avg_daily_demand = db.Column(db.Float, nullable=False)
    demand_std_dev = db.Column(db.Float, nullable=False, default=0.0)
    lead_time_days = db.Column(db.Float, nullable=False)
    lead_time_std_dev = db.Column(db.Float, nullable=False, default=0.0)

    unit_cost = db.Column(db.Numeric(12, 2), nullable=False)
    ordering_cost = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('500.00'))
    holding_rate_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal('20.00'))
    annual_usage_value = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))

    abc_class = db.Column(
        db.Enum(*ABC_CLASSES, name='fc_abc_classes'),
        nullable=False,
        default='C',
        index=True,
    )
    xyz_class = db.Column(
        db.Enum(*XYZ_CLASSES, name='fc_xyz_classes'),
        nullable=False,
        default='X',
        index=True,
    )

    current_on_hand = db.Column(db.Integer, nullable=False, default=0)
    safety_stock_units = db.Column(db.Integer, nullable=False, default=0)
    reorder_point_units = db.Column(db.Integer, nullable=False, default=0)
    eoq_units = db.Column(db.Integer, nullable=False, default=0)

    active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    forecast_runs = db.relationship(
        'DemandForecastRun',
        backref='profile',
        lazy=True,
        cascade='all, delete-orphan',
    )
    proposals = db.relationship(
        'AutoReplenishmentProposal',
        backref='profile',
        lazy=True,
        cascade='all, delete-orphan',
    )

    def to_dict(self):
        return {
            'id': self.id,
            'sku': self.sku,
            'part_name': self.part_name,
            'seasonal_category': self.seasonal_category,
            'warehouse_code': self.warehouse_code,
            'avg_daily_demand': round(float(self.avg_daily_demand), 2),
            'demand_std_dev': round(float(self.demand_std_dev), 2),
            'lead_time_days': round(float(self.lead_time_days), 1),
            'lead_time_std_dev': round(float(self.lead_time_std_dev), 1),
            'unit_cost': float(self.unit_cost),
            'ordering_cost': float(self.ordering_cost),
            'holding_rate_pct': float(self.holding_rate_pct),
            'annual_usage_value': float(self.annual_usage_value),
            'abc_class': self.abc_class,
            'xyz_class': self.xyz_class,
            'abc_xyz_class': f"{self.abc_class}{self.xyz_class}",
            'current_on_hand': self.current_on_hand,
            'safety_stock_units': self.safety_stock_units,
            'reorder_point_units': self.reorder_point_units,
            'eoq_units': self.eoq_units,
            'below_rop': self.current_on_hand <= self.reorder_point_units,
            'active': self.active,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class DemandForecastRun(db.Model):
    __tablename__ = 'fc_demand_forecast_runs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    run_ref = db.Column(db.String(48), nullable=False, index=True)
    profile_id = db.Column(
        db.Integer,
        db.ForeignKey('fc_spare_demand_profiles.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    forecast_month_num = db.Column(db.Integer, nullable=False)
    projected_monthly_units = db.Column(db.Integer, nullable=False)
    seasonal_index = db.Column(db.Float, nullable=False)
    demand_intensity = db.Column(db.String(32), nullable=False)
    recommended_stock_cover_days = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'run_ref': self.run_ref,
            'profile_id': self.profile_id,
            'forecast_month_num': self.forecast_month_num,
            'projected_monthly_units': self.projected_monthly_units,
            'seasonal_index': round(float(self.seasonal_index), 2),
            'demand_intensity': self.demand_intensity,
            'recommended_stock_cover_days': round(float(self.recommended_stock_cover_days), 1),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class AutoReplenishmentProposal(db.Model):
    __tablename__ = 'fc_replenishment_proposals'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    proposal_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    profile_id = db.Column(
        db.Integer,
        db.ForeignKey('fc_spare_demand_profiles.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    current_stock_at_trigger = db.Column(db.Integer, nullable=False)
    reorder_point = db.Column(db.Integer, nullable=False)
    proposed_qty = db.Column(db.Integer, nullable=False)
    estimated_order_value = db.Column(db.Numeric(12, 2), nullable=False)
    urgency = db.Column(
        db.Enum(*URGENCY_LEVELS, name='fc_proposal_urgency'),
        nullable=False,
        index=True,
    )
    status = db.Column(
        db.Enum(*PROPOSAL_STATUSES, name='fc_proposal_statuses'),
        nullable=False,
        default='PENDING_APPROVAL',
        index=True,
    )
    approved_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
    )
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    reviewed_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'proposal_ref': self.proposal_ref,
            'profile_id': self.profile_id,
            'sku': self.profile.sku if self.profile else None,
            'part_name': self.profile.part_name if self.profile else None,
            'warehouse_code': self.profile.warehouse_code if self.profile else None,
            'current_stock_at_trigger': self.current_stock_at_trigger,
            'reorder_point': self.reorder_point,
            'proposed_qty': self.proposed_qty,
            'estimated_order_value': float(self.estimated_order_value),
            'urgency': self.urgency,
            'status': self.status,
            'approved_by_user_id': self.approved_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'reviewed_at': self.reviewed_at.isoformat() if self.reviewed_at else None,
        }
