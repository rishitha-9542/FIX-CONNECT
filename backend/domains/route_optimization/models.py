"""
FIXCONNECT - Route Optimization & Dispatch Wave ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class DispatchWavePlan(db.Model):
    __tablename__ = 'ro_wave_plans'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    wave_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    service_date = db.Column(db.String(10), nullable=False, index=True)
    zone_name = db.Column(db.String(64), nullable=False, index=True)
    shift_window = db.Column(db.String(24), nullable=False, default='MORNING')
    depot_lat = db.Column(db.Float, nullable=False, default=16.5062)
    depot_lon = db.Column(db.Float, nullable=False, default=80.6480)
    total_distance_km = db.Column(db.Float, nullable=False, default=0.0)
    estimated_drive_min = db.Column(db.Float, nullable=False, default=0.0)
    fuel_budget_inr = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    co2_kg_estimate = db.Column(db.Float, nullable=False, default=0.0)
    status = db.Column(db.String(24), nullable=False, default='DRAFT', index=True)
    created_by_user_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'wave_code': self.wave_code,
            'service_date': self.service_date,
            'zone_name': self.zone_name,
            'shift_window': self.shift_window,
            'depot_lat': float(self.depot_lat),
            'depot_lon': float(self.depot_lon),
            'total_distance_km': round(float(self.total_distance_km or 0.0), 2),
            'estimated_drive_min': round(float(self.estimated_drive_min or 0.0), 1),
            'fuel_budget_inr': float(self.fuel_budget_inr or 0.0),
            'co2_kg_estimate': round(float(self.co2_kg_estimate or 0.0), 3),
            'status': self.status,
            'created_by_user_id': self.created_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class TechnicianRouteStop(db.Model):
    __tablename__ = 'ro_route_stops'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    stop_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    wave_id = db.Column(db.Integer, db.ForeignKey('ro_wave_plans.id', ondelete='CASCADE'), nullable=False, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    booking_id = db.Column(db.String(32), nullable=False, index=True)
    stop_sequence = db.Column(db.Integer, nullable=False, default=1)
    customer_area = db.Column(db.String(80), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    leg_distance_km = db.Column(db.Float, nullable=False, default=0.0)
    leg_drive_min = db.Column(db.Float, nullable=False, default=0.0)
    service_duration_min = db.Column(db.Integer, nullable=False, default=45)
    planned_eta = db.Column(db.String(16), nullable=True)
    status = db.Column(db.String(24), nullable=False, default='PLANNED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'stop_ref': self.stop_ref,
            'wave_id': self.wave_id,
            'technician_id': self.technician_id,
            'booking_id': self.booking_id,
            'stop_sequence': self.stop_sequence,
            'customer_area': self.customer_area,
            'latitude': float(self.latitude),
            'longitude': float(self.longitude),
            'leg_distance_km': round(float(self.leg_distance_km or 0.0), 2),
            'leg_drive_min': round(float(self.leg_drive_min or 0.0), 1),
            'service_duration_min': self.service_duration_min,
            'planned_eta': self.planned_eta,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class EmergencySlotInsertion(db.Model):
    __tablename__ = 'ro_emergency_insertions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    insertion_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    wave_id = db.Column(db.Integer, db.ForeignKey('ro_wave_plans.id', ondelete='CASCADE'), nullable=False, index=True)
    booking_id = db.Column(db.String(32), nullable=False, index=True)
    recommended_technician_id = db.Column(db.Integer, nullable=False)
    insert_at_sequence = db.Column(db.Integer, nullable=False)
    marginal_detour_km = db.Column(db.Float, nullable=False)
    marginal_delay_min = db.Column(db.Float, nullable=False)
    urgency_tier = db.Column(db.String(20), nullable=False, default='HIGH')
    decision = db.Column(db.String(24), nullable=False, default='PROPOSED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'insertion_ref': self.insertion_ref,
            'wave_id': self.wave_id,
            'booking_id': self.booking_id,
            'recommended_technician_id': self.recommended_technician_id,
            'insert_at_sequence': self.insert_at_sequence,
            'marginal_detour_km': round(float(self.marginal_detour_km or 0.0), 2),
            'marginal_delay_min': round(float(self.marginal_delay_min or 0.0), 1),
            'urgency_tier': self.urgency_tier,
            'decision': self.decision,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class MileageFuelClaim(db.Model):
    __tablename__ = 'ro_mileage_claims'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    claim_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    wave_id = db.Column(db.Integer, db.ForeignKey('ro_wave_plans.id', ondelete='CASCADE'), nullable=False, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    odometer_start_km = db.Column(db.Float, nullable=False)
    odometer_end_km = db.Column(db.Float, nullable=False)
    claimed_distance_km = db.Column(db.Float, nullable=False)
    planned_distance_km = db.Column(db.Float, nullable=False)
    variance_pct = db.Column(db.Float, nullable=False, default=0.0)
    reimbursement_inr = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='PENDING', index=True)
    reviewer_note = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'claim_ref': self.claim_ref,
            'wave_id': self.wave_id,
            'technician_id': self.technician_id,
            'odometer_start_km': round(float(self.odometer_start_km), 1),
            'odometer_end_km': round(float(self.odometer_end_km), 1),
            'claimed_distance_km': round(float(self.claimed_distance_km), 2),
            'planned_distance_km': round(float(self.planned_distance_km), 2),
            'variance_pct': round(float(self.variance_pct), 1),
            'reimbursement_inr': float(self.reimbursement_inr or 0.0),
            'status': self.status,
            'reviewer_note': self.reviewer_note,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
