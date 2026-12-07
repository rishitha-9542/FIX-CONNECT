"""
FIXCONNECT - Technician Safety Gear ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class TechnicianPpeKit(db.Model):
    __tablename__ = 'tsg_gear_kits'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    kit_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    insulated_gloves_grade = db.Column(db.String(24), nullable=False, default='CLASS_0_1000V')
    voltage_tester_serial = db.Column(db.String(48), nullable=False, unique=True, index=True)
    calibration_expiry = db.Column(db.String(10), nullable=False, index=True)
    status = db.Column(db.String(24), nullable=False, default='COMPLIANT', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'kit_ref': self.kit_ref,
            'technician_id': self.technician_id,
            'insulated_gloves_grade': self.insulated_gloves_grade,
            'voltage_tester_serial': self.voltage_tester_serial,
            'calibration_expiry': self.calibration_expiry,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class PpeSafetyInspection(db.Model):
    __tablename__ = 'tsg_inspections'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    inspect_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    kit_id = db.Column(
        db.Integer,
        db.ForeignKey('tsg_gear_kits.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    gloves_intact = db.Column(db.Boolean, nullable=False)
    boots_compliant = db.Column(db.Boolean, nullable=False)
    tester_reading_ok = db.Column(db.Boolean, nullable=False)
    passed = db.Column(db.Boolean, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'inspect_ref': self.inspect_ref,
            'kit_id': self.kit_id,
            'gloves_intact': bool(self.gloves_intact),
            'boots_compliant': bool(self.boots_compliant),
            'tester_reading_ok': bool(self.tester_reading_ok),
            'passed': bool(self.passed),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ToolCalibrationLog(db.Model):
    __tablename__ = 'tsg_calibration_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    cal_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    kit_id = db.Column(
        db.Integer,
        db.ForeignKey('tsg_gear_kits.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    lab_name = db.Column(db.String(80), nullable=False)
    new_expiry_date = db.Column(db.String(10), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'cal_ref': self.cal_ref,
            'kit_id': self.kit_id,
            'lab_name': self.lab_name,
            'new_expiry_date': self.new_expiry_date,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class SafetyDispatchLockout(db.Model):
    __tablename__ = 'tsg_safety_lockouts'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    lock_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    reason = db.Column(db.String(160), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'lock_ref': self.lock_ref,
            'technician_id': self.technician_id,
            'reason': self.reason,
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
