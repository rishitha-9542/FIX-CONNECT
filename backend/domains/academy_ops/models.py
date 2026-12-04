"""
FIXCONNECT - Technician Academy, Practical Signoff & Toolkit Calibration ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


COURSE_CATEGORIES = ('AIR_CONDITIONER', 'WASHING_MACHINE', 'REFRIGERATOR', 'RO_PURIFIER', 'ELECTRONICS_SAFETY')
ENROLLMENT_STATUSES = ('ENROLLED', 'THEORY_PASSED', 'PRACTICAL_PENDING', 'CERTIFIED', 'FAILED', 'EXPIRED')
SIGNOFF_VERDICTS = ('PASSED', 'RETEST_REQUIRED')
TOOL_TYPES = (
    'DIGITAL_MULTIMETER',
    'MANIFOLD_GAUGE_R32',
    'VACUUM_PUMP',
    'ESD_WORKSTATION',
    'TDS_EC_METER',
    'LEAK_DETECTOR',
    'CLAMP_METER',
)
TOOL_STATUSES = ('AVAILABLE', 'ISSUED', 'CALIBRATION_DUE', 'LOCKED_OUT', 'MAINTENANCE')


class AcademyCourse(db.Model):
    __tablename__ = 'academy_courses'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    course_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    title = db.Column(db.String(180), nullable=False)
    category = db.Column(db.Enum(*COURSE_CATEGORIES, name='acad_course_categories'), nullable=False, index=True)
    duration_hours = db.Column(db.Integer, nullable=False, default=6)
    passing_score_pct = db.Column(db.Float, nullable=False, default=80.0)
    badge_name = db.Column(db.String(120), nullable=False)
    requires_practical_signoff = db.Column(db.Boolean, nullable=False, default=True)
    is_mandatory_safety = db.Column(db.Boolean, nullable=False, default=False)
    active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    enrollments = db.relationship('TechnicianEnrollment', backref='course', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'course_code': self.course_code,
            'title': self.title,
            'category': self.category,
            'duration_hours': self.duration_hours,
            'passing_score_pct': self.passing_score_pct,
            'badge_name': self.badge_name,
            'requires_practical_signoff': self.requires_practical_signoff,
            'is_mandatory_safety': self.is_mandatory_safety,
            'active': self.active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class TechnicianEnrollment(db.Model):
    __tablename__ = 'academy_enrollments'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    enrollment_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    technician_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    course_id = db.Column(
        db.Integer,
        db.ForeignKey('academy_courses.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    exam_score_pct = db.Column(db.Float, nullable=True)
    attempts_count = db.Column(db.Integer, nullable=False, default=0)
    certificate_id = db.Column(db.String(64), nullable=True, index=True)
    status = db.Column(db.Enum(*ENROLLMENT_STATUSES, name='acad_enrollment_statuses'), nullable=False, default='ENROLLED', index=True)
    enrolled_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    certified_at = db.Column(db.DateTime, nullable=True)
    expires_at = db.Column(db.Date, nullable=True)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    signoffs = db.relationship('PracticalSignoff', backref='enrollment', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'enrollment_ref': self.enrollment_ref,
            'technician_id': self.technician_id,
            'course_id': self.course_id,
            'course_code': self.course.course_code if self.course else None,
            'course_title': self.course.title if self.course else None,
            'exam_score_pct': self.exam_score_pct,
            'attempts_count': self.attempts_count,
            'certificate_id': self.certificate_id,
            'status': self.status,
            'enrolled_at': self.enrolled_at.isoformat() if self.enrolled_at else None,
            'certified_at': self.certified_at.isoformat() if self.certified_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
        }


class PracticalSignoff(db.Model):
    __tablename__ = 'academy_practical_signoffs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    signoff_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    enrollment_id = db.Column(
        db.Integer,
        db.ForeignKey('academy_enrollments.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    technician_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    supervisor_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    lab_score_pct = db.Column(db.Float, nullable=False)
    safety_checklist_passed = db.Column(db.Boolean, nullable=False, default=True)
    remarks = db.Column(db.Text, nullable=True)
    verdict = db.Column(db.Enum(*SIGNOFF_VERDICTS, name='acad_signoff_verdicts'), nullable=False)
    signed_off_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'signoff_ref': self.signoff_ref,
            'enrollment_id': self.enrollment_id,
            'technician_id': self.technician_id,
            'supervisor_user_id': self.supervisor_user_id,
            'lab_score_pct': self.lab_score_pct,
            'safety_checklist_passed': self.safety_checklist_passed,
            'remarks': self.remarks,
            'verdict': self.verdict,
            'signed_off_at': self.signed_off_at.isoformat() if self.signed_off_at else None,
        }


class ToolkitAsset(db.Model):
    __tablename__ = 'academy_toolkit_assets'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    asset_tag = db.Column(db.String(48), unique=True, nullable=False, index=True)
    tool_type = db.Column(db.Enum(*TOOL_TYPES, name='acad_tool_types'), nullable=False, index=True)
    brand_model = db.Column(db.String(120), nullable=False)
    serial_number = db.Column(db.String(80), unique=True, nullable=False, index=True)
    assigned_technician_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    requires_calibration = db.Column(db.Boolean, nullable=False, default=True)
    calibration_interval_days = db.Column(db.Integer, nullable=False, default=180)
    last_calibrated_on = db.Column(db.Date, nullable=True)
    next_calibration_due = db.Column(db.Date, nullable=True, index=True)
    status = db.Column(db.Enum(*TOOL_STATUSES, name='acad_tool_statuses'), nullable=False, default='AVAILABLE', index=True)
    assigned_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    calibration_logs = db.relationship('ToolkitCalibrationLog', backref='toolkit', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'asset_tag': self.asset_tag,
            'tool_type': self.tool_type,
            'brand_model': self.brand_model,
            'serial_number': self.serial_number,
            'assigned_technician_id': self.assigned_technician_id,
            'requires_calibration': self.requires_calibration,
            'calibration_interval_days': self.calibration_interval_days,
            'last_calibrated_on': self.last_calibrated_on.isoformat() if self.last_calibrated_on else None,
            'next_calibration_due': self.next_calibration_due.isoformat() if self.next_calibration_due else None,
            'status': self.status,
            'assigned_at': self.assigned_at.isoformat() if self.assigned_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ToolkitCalibrationLog(db.Model):
    __tablename__ = 'academy_toolkit_calibration_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    calibration_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    toolkit_id = db.Column(
        db.Integer,
        db.ForeignKey('academy_toolkit_assets.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    calibrated_by_lab = db.Column(db.String(120), nullable=False)
    certificate_number = db.Column(db.String(80), nullable=False)
    calibrated_on = db.Column(db.Date, nullable=False)
    next_due_on = db.Column(db.Date, nullable=False)
    drift_deviation_pct = db.Column(db.Float, nullable=False, default=0.0)
    passed = db.Column(db.Boolean, nullable=False, default=True)
    recorded_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'calibration_ref': self.calibration_ref,
            'toolkit_id': self.toolkit_id,
            'calibrated_by_lab': self.calibrated_by_lab,
            'certificate_number': self.certificate_number,
            'calibrated_on': self.calibrated_on.isoformat() if self.calibrated_on else None,
            'next_due_on': self.next_due_on.isoformat() if self.next_due_on else None,
            'drift_deviation_pct': self.drift_deviation_pct,
            'passed': self.passed,
            'recorded_by_user_id': self.recorded_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
