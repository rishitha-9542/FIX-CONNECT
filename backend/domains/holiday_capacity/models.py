"""
FIXCONNECT - Holiday Capacity ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class HolidayCalendarEvent(db.Model):
    __tablename__ = 'hcap_calendar_events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    event_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    event_name = db.Column(db.String(100), nullable=False)
    city_code = db.Column(db.String(24), nullable=False, index=True)
    event_date = db.Column(db.String(10), nullable=False, index=True)
    demand_factor = db.Column(db.Float, nullable=False, default=1.35)
    overtime_bonus_inr = db.Column(db.Float, nullable=False, default=250.0)
    is_blackout = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'event_code': self.event_code,
            'event_name': self.event_name,
            'city_code': self.city_code,
            'event_date': self.event_date,
            'demand_factor': round(float(self.demand_factor), 2),
            'overtime_bonus_inr': round(float(self.overtime_bonus_inr), 2),
            'is_blackout': bool(self.is_blackout),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class StandbyRosterSlot(db.Model):
    __tablename__ = 'hcap_standby_rosters'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    roster_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    event_id = db.Column(
        db.Integer,
        db.ForeignKey('hcap_calendar_events.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    zone_code = db.Column(db.String(32), nullable=False)
    shift_window = db.Column(db.String(32), nullable=False, default='09:00-18:00')
    status = db.Column(db.String(24), nullable=False, default='INVITED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'roster_ref': self.roster_ref,
            'event_id': self.event_id,
            'technician_id': self.technician_id,
            'zone_code': self.zone_code,
            'shift_window': self.shift_window,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ZoneCapacityQuota(db.Model):
    __tablename__ = 'hcap_zone_quotas'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    quota_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    event_id = db.Column(
        db.Integer,
        db.ForeignKey('hcap_calendar_events.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    zone_code = db.Column(db.String(32), nullable=False, index=True)
    max_bookings = db.Column(db.Integer, nullable=False)
    booked_count = db.Column(db.Integer, nullable=False, default=0)
    blackout_active = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'quota_ref': self.quota_ref,
            'event_id': self.event_id,
            'zone_code': self.zone_code,
            'max_bookings': self.max_bookings,
            'booked_count': self.booked_count,
            'blackout_active': bool(self.blackout_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class HolidayCapacityReservation(db.Model):
    __tablename__ = 'hcap_slot_reservations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    reservation_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    quota_id = db.Column(
        db.Integer,
        db.ForeignKey('hcap_zone_quotas.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    booking_id = db.Column(db.Integer, nullable=False, index=True)
    bonus_committed_inr = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'reservation_ref': self.reservation_ref,
            'quota_id': self.quota_id,
            'booking_id': self.booking_id,
            'bonus_committed_inr': round(float(self.bonus_committed_inr), 2),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
