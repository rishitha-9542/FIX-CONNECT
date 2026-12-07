"""
FIXCONNECT - Asset Lifecycle ORM Models
Tracks household appliances, IoT error telemetry events, predictive PM schedules,
and economic repair-vs-replace evaluations.
"""

from datetime import datetime, timezone
from backend.extensions import db


class HouseholdApplianceAsset(db.Model):
    __tablename__ = 'al_appliance_assets'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    asset_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    category = db.Column(db.String(64), nullable=False, index=True)
    brand = db.Column(db.String(80), nullable=False)
    model_number = db.Column(db.String(100), nullable=False)
    serial_number = db.Column(db.String(100), nullable=True)
    purchase_date = db.Column(db.String(10), nullable=False)
    purchase_price_inr = db.Column(db.Numeric(12, 2), nullable=False)
    expected_lifespan_years = db.Column(db.Integer, nullable=False, default=10)
    annual_kwh_baseline = db.Column(db.Float, nullable=False, default=420.0)
    health_score = db.Column(db.Integer, nullable=False, default=95)
    cumulative_repair_spend_inr = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    status = db.Column(db.String(24), nullable=False, default='ACTIVE', index=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def to_dict(self):
        return {
            'id': self.id,
            'asset_code': self.asset_code,
            'customer_id': self.customer_id,
            'category': self.category,
            'brand': self.brand,
            'model_number': self.model_number,
            'serial_number': self.serial_number,
            'purchase_date': self.purchase_date,
            'purchase_price_inr': float(self.purchase_price_inr or 0.0),
            'expected_lifespan_years': self.expected_lifespan_years,
            'annual_kwh_baseline': float(self.annual_kwh_baseline or 0.0),
            'health_score': self.health_score,
            'cumulative_repair_spend_inr': float(self.cumulative_repair_spend_inr or 0.0),
            'status': self.status,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class ApplianceErrorTelemetry(db.Model):
    __tablename__ = 'al_error_telemetry'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    telemetry_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    asset_id = db.Column(db.Integer, db.ForeignKey('al_appliance_assets.id', ondelete='CASCADE'), nullable=False, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    error_code = db.Column(db.String(32), nullable=False, index=True)
    component_subsystem = db.Column(db.String(64), nullable=False)
    severity = db.Column(db.String(20), nullable=False, default='MEDIUM', index=True)
    diagnostic_summary = db.Column(db.Text, nullable=False)
    estimated_repair_cost_inr = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    voltage_reading_v = db.Column(db.Float, nullable=True)
    ambient_temp_c = db.Column(db.Float, nullable=True)
    auto_pm_triggered = db.Column(db.Boolean, nullable=False, default=False)
    acknowledged_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'telemetry_ref': self.telemetry_ref,
            'asset_id': self.asset_id,
            'customer_id': self.customer_id,
            'error_code': self.error_code,
            'component_subsystem': self.component_subsystem,
            'severity': self.severity,
            'diagnostic_summary': self.diagnostic_summary,
            'estimated_repair_cost_inr': float(self.estimated_repair_cost_inr or 0.0),
            'voltage_reading_v': self.voltage_reading_v,
            'ambient_temp_c': self.ambient_temp_c,
            'auto_pm_triggered': bool(self.auto_pm_triggered),
            'acknowledged_at': self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class PredictivePmSchedule(db.Model):
    __tablename__ = 'al_pm_schedules'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    schedule_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    asset_id = db.Column(db.Integer, db.ForeignKey('al_appliance_assets.id', ondelete='CASCADE'), nullable=False, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    task_title = db.Column(db.String(140), nullable=False)
    interval_days = db.Column(db.Integer, nullable=False, default=180)
    next_due_date = db.Column(db.String(10), nullable=False, index=True)
    priority = db.Column(db.String(20), nullable=False, default='ROUTINE', index=True)
    status = db.Column(db.String(24), nullable=False, default='SCHEDULED', index=True)
    estimated_cost_inr = db.Column(db.Numeric(10, 2), nullable=False, default=499.0)
    completed_booking_id = db.Column(db.String(20), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'schedule_ref': self.schedule_ref,
            'asset_id': self.asset_id,
            'customer_id': self.customer_id,
            'task_title': self.task_title,
            'interval_days': self.interval_days,
            'next_due_date': self.next_due_date,
            'priority': self.priority,
            'status': self.status,
            'estimated_cost_inr': float(self.estimated_cost_inr or 0.0),
            'completed_booking_id': self.completed_booking_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class RepairReplaceEvaluation(db.Model):
    __tablename__ = 'al_repair_evaluations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    evaluation_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    asset_id = db.Column(db.Integer, db.ForeignKey('al_appliance_assets.id', ondelete='CASCADE'), nullable=False, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    proposed_repair_cost_inr = db.Column(db.Numeric(12, 2), nullable=False)
    replacement_price_inr = db.Column(db.Numeric(12, 2), nullable=False)
    depreciated_book_value_inr = db.Column(db.Numeric(12, 2), nullable=False)
    annual_energy_savings_inr = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    ber_ratio = db.Column(db.Float, nullable=False)
    payback_months = db.Column(db.Float, nullable=False)
    recommendation = db.Column(db.String(32), nullable=False, index=True)
    rationale = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'evaluation_ref': self.evaluation_ref,
            'asset_id': self.asset_id,
            'customer_id': self.customer_id,
            'proposed_repair_cost_inr': float(self.proposed_repair_cost_inr or 0.0),
            'replacement_price_inr': float(self.replacement_price_inr or 0.0),
            'depreciated_book_value_inr': float(self.depreciated_book_value_inr or 0.0),
            'annual_energy_savings_inr': float(self.annual_energy_savings_inr or 0.0),
            'ber_ratio': round(float(self.ber_ratio or 0.0), 4),
            'payback_months': round(float(self.payback_months or 0.0), 1),
            'recommendation': self.recommendation,
            'rationale': self.rationale,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
