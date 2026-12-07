"""
FIXCONNECT - Workforce Rostering, Leave & Shift Swap ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


SHIFT_SLOTS = ('MORNING', 'AFTERNOON', 'EVENING', 'EMERGENCY_STANDBY')
SHIFT_STATUSES = ('SCHEDULED', 'CHECKED_IN', 'COMPLETED', 'SWAP_PENDING', 'CANCELLED')

LEAVE_REQUEST_TYPES = ('CASUAL_LEAVE', 'SICK_LEAVE', 'COMP_OFF_EARNED', 'COMP_OFF_REDEEM')
LEAVE_STATUSES = ('PENDING', 'APPROVED', 'REJECTED')

SWAP_STATUSES = ('PENDING_PEER', 'PENDING_ADMIN', 'APPROVED', 'REJECTED')


class TechnicianShiftAssignment(db.Model):
    __tablename__ = 'wf_shift_assignments'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    shift_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    technician_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    shift_date = db.Column(db.Date, nullable=False, index=True)
    slot = db.Column(
        db.Enum(*SHIFT_SLOTS, name='wf_shift_slots'),
        nullable=False,
        index=True,
    )
    zone_code = db.Column(db.String(60), nullable=False, index=True)
    is_holiday_shift = db.Column(db.Boolean, nullable=False, default=False)
    overtime_multiplier = db.Column(db.Float, nullable=False, default=1.0)
    status = db.Column(
        db.Enum(*SHIFT_STATUSES, name='wf_shift_statuses'),
        nullable=False,
        default='SCHEDULED',
        index=True,
    )
    checked_in_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    technician = db.relationship('User', foreign_keys=[technician_id], lazy=True)
    swap_requests = db.relationship(
        'ShiftSwapRequest',
        backref='shift',
        lazy=True,
        cascade='all, delete-orphan',
    )

    def to_dict(self):
        tech_name = None
        if self.technician:
            if self.technician.technician_profile:
                tech_name = self.technician.technician_profile.name
            else:
                tech_name = self.technician.email
        return {
            'id': self.id,
            'shift_ref': self.shift_ref,
            'technician_id': self.technician_id,
            'technician_name': tech_name,
            'shift_date': self.shift_date.isoformat() if self.shift_date else None,
            'slot': self.slot,
            'zone_code': self.zone_code,
            'is_holiday_shift': bool(self.is_holiday_shift),
            'overtime_multiplier': float(self.overtime_multiplier),
            'status': self.status,
            'checked_in_at': self.checked_in_at.isoformat() if self.checked_in_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class LeaveCompOffRequest(db.Model):
    __tablename__ = 'wf_leave_compoff_requests'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    request_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    technician_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    request_type = db.Column(
        db.Enum(*LEAVE_REQUEST_TYPES, name='wf_leave_request_types'),
        nullable=False,
        index=True,
    )
    start_date = db.Column(db.Date, nullable=False, index=True)
    end_date = db.Column(db.Date, nullable=False)
    hours_or_days = db.Column(db.Float, nullable=False, default=1.0)
    reason = db.Column(db.String(500), nullable=False)
    status = db.Column(
        db.Enum(*LEAVE_STATUSES, name='wf_leave_statuses'),
        nullable=False,
        default='PENDING',
        index=True,
    )
    reviewed_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
    )
    reviewed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    technician = db.relationship('User', foreign_keys=[technician_id], lazy=True)
    reviewer = db.relationship('User', foreign_keys=[reviewed_by_user_id], lazy=True)

    def to_dict(self):
        tech_name = None
        if self.technician:
            if self.technician.technician_profile:
                tech_name = self.technician.technician_profile.name
            else:
                tech_name = self.technician.email
        return {
            'id': self.id,
            'request_ref': self.request_ref,
            'technician_id': self.technician_id,
            'technician_name': tech_name,
            'request_type': self.request_type,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'hours_or_days': float(self.hours_or_days),
            'reason': self.reason,
            'status': self.status,
            'reviewed_by_user_id': self.reviewed_by_user_id,
            'reviewed_at': self.reviewed_at.isoformat() if self.reviewed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ShiftSwapRequest(db.Model):
    __tablename__ = 'wf_shift_swap_requests'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    swap_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    shift_id = db.Column(
        db.Integer,
        db.ForeignKey('wf_shift_assignments.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    requesting_tech_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    target_tech_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    reason = db.Column(db.String(500), nullable=False)
    status = db.Column(
        db.Enum(*SWAP_STATUSES, name='wf_swap_statuses'),
        nullable=False,
        default='PENDING_PEER',
        index=True,
    )
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    resolved_at = db.Column(db.DateTime, nullable=True)

    requesting_tech = db.relationship('User', foreign_keys=[requesting_tech_id], lazy=True)
    target_tech = db.relationship('User', foreign_keys=[target_tech_id], lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'swap_ref': self.swap_ref,
            'shift_id': self.shift_id,
            'shift_ref': self.shift.shift_ref if self.shift else None,
            'shift_date': self.shift.shift_date.isoformat() if self.shift and self.shift.shift_date else None,
            'shift_slot': self.shift.slot if self.shift else None,
            'zone_code': self.shift.zone_code if self.shift else None,
            'requesting_tech_id': self.requesting_tech_id,
            'target_tech_id': self.target_tech_id,
            'reason': self.reason,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
        }
