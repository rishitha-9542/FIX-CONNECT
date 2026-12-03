"""
FIXCONNECT - Technician Shift Telemetry, Availability & Dispatch Audit ORM Models
Persists live technician availability toggles, vehicle odometer/fuel TA/DA state,
and intelligent dispatch assignment decisions.
"""

from datetime import datetime
from backend.extensions import db


class TechnicianShiftLog(db.Model):
    __tablename__ = 'technician_shift_logs'

    technician_id = db.Column(db.Integer, db.ForeignKey('technicians.id', ondelete='CASCADE'), primary_key=True)
    availability = db.Column(db.String(20), nullable=False, default='AVAILABLE', index=True)
    vehicle_info = db.Column(db.String(120), nullable=False, default='Two-Wheeler Service Unit')
    current_lat = db.Column(db.Float, nullable=False, default=16.5062)
    current_lon = db.Column(db.Float, nullable=False, default=80.6480)
    odometer_km_today = db.Column(db.Float, nullable=False, default=0.0)
    shift_note = db.Column(db.String(255))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    FUEL_ALLOWANCE_RATE_INR_PER_KM = 3.50

    def to_dict(self):
        km = round(float(self.odometer_km_today or 0.0), 1)
        return {
            'technician_id': self.technician_id,
            'availability': self.availability,
            'vehicle_info': self.vehicle_info,
            'current_lat': float(self.current_lat),
            'current_lon': float(self.current_lon),
            'odometer_km_today': km,
            'fuel_allowance_inr': round(km * self.FUEL_ALLOWANCE_RATE_INR_PER_KM, 2),
            'shift_note': self.shift_note,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class DispatchAssignmentLog(db.Model):
    __tablename__ = 'dispatch_assignment_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    booking_id = db.Column(db.String(40), nullable=False, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    composite_priority_score = db.Column(db.Float, nullable=False, default=0.0)
    fatigue_score = db.Column(db.Float, nullable=False, default=0.0)
    transit_minutes = db.Column(db.Float, nullable=False, default=15.0)
    assigned_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    notes = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'booking_id': self.booking_id,
            'technician_id': self.technician_id,
            'composite_priority_score': round(float(self.composite_priority_score), 2),
            'fatigue_score': round(float(self.fatigue_score), 1),
            'transit_minutes': round(float(self.transit_minutes), 1),
            'assigned_by_user_id': self.assigned_by_user_id,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
