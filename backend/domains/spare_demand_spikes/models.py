"""
FIXCONNECT - Spare Demand Spikes ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class RegionalWeatherSignal(db.Model):
    __tablename__ = 'sds_weather_triggers'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    signal_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    city_code = db.Column(db.String(24), nullable=False, index=True)
    condition_type = db.Column(db.String(32), nullable=False)
    severity_multiplier = db.Column(db.Float, nullable=False, default=1.5)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'signal_ref': self.signal_ref,
            'city_code': self.city_code,
            'condition_type': self.condition_type,
            'severity_multiplier': round(float(self.severity_multiplier), 2),
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class SpareBufferOverride(db.Model):
    __tablename__ = 'sds_buffer_overrides'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    override_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    signal_id = db.Column(
        db.Integer,
        db.ForeignKey('sds_weather_triggers.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    sku_code = db.Column(db.String(40), nullable=False, index=True)
    base_buffer_qty = db.Column(db.Integer, nullable=False)
    boosted_buffer_qty = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'override_ref': self.override_ref,
            'signal_id': self.signal_id,
            'sku_code': self.sku_code,
            'base_buffer_qty': self.base_buffer_qty,
            'boosted_buffer_qty': self.boosted_buffer_qty,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class EmergencyReplenishTrigger(db.Model):
    __tablename__ = 'sds_emergency_pos'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    trigger_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    override_id = db.Column(
        db.Integer,
        db.ForeignKey('sds_buffer_overrides.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    sku_code = db.Column(db.String(40), nullable=False)
    qty_ordered = db.Column(db.Integer, nullable=False)
    estimated_cost_inr = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(24), nullable=False, default='TRIGGERED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'trigger_ref': self.trigger_ref,
            'override_id': self.override_id,
            'sku_code': self.sku_code,
            'qty_ordered': self.qty_ordered,
            'estimated_cost_inr': round(float(self.estimated_cost_inr), 2),
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class SpikeStockoutSaveLog(db.Model):
    __tablename__ = 'sds_stockout_saves'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    save_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    city_code = db.Column(db.String(24), nullable=False, index=True)
    sku_code = db.Column(db.String(40), nullable=False)
    bookings_protected = db.Column(db.Integer, nullable=False)
    recorded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'save_ref': self.save_ref,
            'city_code': self.city_code,
            'sku_code': self.sku_code,
            'bookings_protected': self.bookings_protected,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
        }
