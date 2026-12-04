"""
FIXCONNECT - Doorstep Appointment Slot Reservation ORM Model
Persists technician time-slot reservations and locality metadata across restarts.
"""

from datetime import datetime
from backend.extensions import db


class SlotReservation(db.Model):
    __tablename__ = 'slot_reservations'

    slot_key = db.Column(db.String(80), primary_key=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    slot_date = db.Column(db.String(20), nullable=False, index=True)
    slot_id = db.Column(db.String(30), nullable=False)
    time_slot = db.Column(db.String(60), nullable=False)
    booking_id = db.Column(db.String(40), index=True)
    locality = db.Column(db.String(100), default='Benz Circle')
    is_booked = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'slot_key': self.slot_key,
            'technician_id': self.technician_id,
            'slot_date': self.slot_date,
            'slot_id': self.slot_id,
            'time_slot': self.time_slot,
            'booking_id': self.booking_id,
            'locality': self.locality,
            'is_booked': bool(self.is_booked),
        }
