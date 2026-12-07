"""
FIXCONNECT - Fleet Maintenance ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class TechnicianVehicle(db.Model):
    __tablename__ = 'flt_vehicles'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    vehicle_reg = db.Column(db.String(24), nullable=False, unique=True, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    vehicle_type = db.Column(db.String(24), nullable=False, default='EV_SCOOTER')
    odometer_km = db.Column(db.Integer, nullable=False, default=0)
    insurance_expiry = db.Column(db.String(10), nullable=False, index=True)
    puc_expiry = db.Column(db.String(10), nullable=False)
    compliance_status = db.Column(db.String(24), nullable=False, default='COMPLIANT', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'vehicle_reg': self.vehicle_reg,
            'technician_id': self.technician_id,
            'vehicle_type': self.vehicle_type,
            'odometer_km': self.odometer_km,
            'insurance_expiry': self.insurance_expiry,
            'puc_expiry': self.puc_expiry,
            'compliance_status': self.compliance_status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class VehicleServiceLog(db.Model):
    __tablename__ = 'flt_service_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    service_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    vehicle_id = db.Column(
        db.Integer,
        db.ForeignKey('flt_vehicles.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    service_type = db.Column(db.String(32), nullable=False)
    odometer_at_service_km = db.Column(db.Integer, nullable=False)
    cost_inr = db.Column(db.Float, nullable=False)
    next_due_km = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'service_ref': self.service_ref,
            'vehicle_id': self.vehicle_id,
            'service_type': self.service_type,
            'odometer_at_service_km': self.odometer_at_service_km,
            'cost_inr': round(float(self.cost_inr), 2),
            'next_due_km': self.next_due_km,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class EvChargeSession(db.Model):
    __tablename__ = 'flt_ev_charge_sessions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    session_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    vehicle_id = db.Column(
        db.Integer,
        db.ForeignKey('flt_vehicles.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    kwh_consumed = db.Column(db.Float, nullable=False)
    reimbursable_inr = db.Column(db.Float, nullable=False)
    approved = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'session_ref': self.session_ref,
            'vehicle_id': self.vehicle_id,
            'kwh_consumed': round(float(self.kwh_consumed), 2),
            'reimbursable_inr': round(float(self.reimbursable_inr), 2),
            'approved': bool(self.approved),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class VehicleComplianceAlert(db.Model):
    __tablename__ = 'flt_compliance_alerts'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    alert_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    vehicle_id = db.Column(
        db.Integer,
        db.ForeignKey('flt_vehicles.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    alert_code = db.Column(db.String(40), nullable=False)
    due_date = db.Column(db.String(10), nullable=False)
    resolved = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'alert_ref': self.alert_ref,
            'vehicle_id': self.vehicle_id,
            'alert_code': self.alert_code,
            'due_date': self.due_date,
            'resolved': bool(self.resolved),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
