"""
FIXCONNECT - Dispatch SLA Heatmap ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class MicroZoneSlaBucket(db.Model):
    __tablename__ = 'dsh_zone_buckets'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    bucket_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    pincode = db.Column(db.String(12), nullable=False, index=True)
    hour_slot = db.Column(db.String(16), nullable=False)
    avg_dispatch_mins = db.Column(db.Float, nullable=False, default=0.0)
    sla_target_mins = db.Column(db.Float, nullable=False, default=20.0)
    breach_level = db.Column(db.String(16), nullable=False, default='GREEN', index=True)
    recorded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'bucket_ref': self.bucket_ref,
            'pincode': self.pincode,
            'hour_slot': self.hour_slot,
            'avg_dispatch_mins': round(float(self.avg_dispatch_mins), 2),
            'sla_target_mins': round(float(self.sla_target_mins), 2),
            'breach_level': self.breach_level,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
        }


class DispatchLatencySample(db.Model):
    __tablename__ = 'dsh_latency_samples'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    sample_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    bucket_id = db.Column(
        db.Integer,
        db.ForeignKey('dsh_zone_buckets.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    booking_ref = db.Column(db.String(48), nullable=False)
    dispatch_mins = db.Column(db.Float, nullable=False)
    captured_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'sample_ref': self.sample_ref,
            'bucket_id': self.bucket_id,
            'booking_ref': self.booking_ref,
            'dispatch_mins': round(float(self.dispatch_mins), 2),
            'captured_at': self.captured_at.isoformat() if self.captured_at else None,
        }


class MicroZoneSlaAlert(db.Model):
    __tablename__ = 'dsh_zone_alerts'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    alert_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    bucket_id = db.Column(
        db.Integer,
        db.ForeignKey('dsh_zone_buckets.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    pincode = db.Column(db.String(12), nullable=False, index=True)
    severity = db.Column(db.String(16), nullable=False)
    message = db.Column(db.String(180), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'alert_ref': self.alert_ref,
            'bucket_id': self.bucket_id,
            'pincode': self.pincode,
            'severity': self.severity,
            'message': self.message,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ShiftReallocationOrder(db.Model):
    __tablename__ = 'dsh_shift_reallocs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    order_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    alert_id = db.Column(
        db.Integer,
        db.ForeignKey('dsh_zone_alerts.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    from_pincode = db.Column(db.String(12), nullable=False)
    to_pincode = db.Column(db.String(12), nullable=False)
    tech_count = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(24), nullable=False, default='DISPATCHED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'order_ref': self.order_ref,
            'alert_id': self.alert_id,
            'from_pincode': self.from_pincode,
            'to_pincode': self.to_pincode,
            'tech_count': self.tech_count,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
