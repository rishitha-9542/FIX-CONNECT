"""
FIXCONNECT - Service Checklists ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class SopChecklistTemplate(db.Model):
    __tablename__ = 'chk_sop_templates'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    template_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    device_category = db.Column(db.String(48), nullable=False, index=True)
    service_type = db.Column(db.String(32), nullable=False, default='REPAIR')
    title = db.Column(db.String(120), nullable=False)
    estimated_minutes = db.Column(db.Integer, nullable=False, default=45)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'template_code': self.template_code,
            'device_category': self.device_category,
            'service_type': self.service_type,
            'title': self.title,
            'estimated_minutes': self.estimated_minutes,
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class SopTemplateStep(db.Model):
    __tablename__ = 'chk_template_items'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    template_id = db.Column(
        db.Integer,
        db.ForeignKey('chk_sop_templates.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    step_order = db.Column(db.Integer, nullable=False)
    step_title = db.Column(db.String(140), nullable=False)
    is_critical_safety = db.Column(db.Boolean, nullable=False, default=False)
    expected_reading_unit = db.Column(db.String(32), nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'template_id': self.template_id,
            'step_order': self.step_order,
            'step_title': self.step_title,
            'is_critical_safety': bool(self.is_critical_safety),
            'expected_reading_unit': self.expected_reading_unit,
        }


class BookingChecklistExecution(db.Model):
    __tablename__ = 'chk_job_executions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    execution_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    booking_id = db.Column(db.Integer, nullable=False, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    template_id = db.Column(
        db.Integer,
        db.ForeignKey('chk_sop_templates.id', ondelete='RESTRICT'),
        nullable=False,
    )
    completed_steps = db.Column(db.Integer, nullable=False, default=0)
    total_steps = db.Column(db.Integer, nullable=False, default=0)
    safety_passed = db.Column(db.Boolean, nullable=False, default=True)
    customer_signoff_pin = db.Column(db.String(12), nullable=True)
    status = db.Column(db.String(24), nullable=False, default='IN_PROGRESS', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'execution_ref': self.execution_ref,
            'booking_id': self.booking_id,
            'technician_id': self.technician_id,
            'template_id': self.template_id,
            'completed_steps': self.completed_steps,
            'total_steps': self.total_steps,
            'safety_passed': bool(self.safety_passed),
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ChecklistStepObservation(db.Model):
    __tablename__ = 'chk_step_observations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    execution_id = db.Column(
        db.Integer,
        db.ForeignKey('chk_job_executions.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    step_id = db.Column(
        db.Integer,
        db.ForeignKey('chk_template_items.id', ondelete='CASCADE'),
        nullable=False,
    )
    measured_value = db.Column(db.String(64), nullable=True)
    passed = db.Column(db.Boolean, nullable=False, default=True)
    remarks = db.Column(db.String(200), nullable=True)
    recorded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'execution_id': self.execution_id,
            'step_id': self.step_id,
            'measured_value': self.measured_value,
            'passed': bool(self.passed),
            'remarks': self.remarks,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
        }
