"""
FIXCONNECT - Appointment Reminders ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class ReminderCadenceRule(db.Model):
    __tablename__ = 'arm_cadence_rules'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    rule_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    offset_minutes = db.Column(db.Integer, nullable=False, default=120)
    channel = db.Column(db.String(20), nullable=False, default='WHATSAPP')
    template_body = db.Column(db.String(240), nullable=False)
    respect_quiet_hours = db.Column(db.Boolean, nullable=False, default=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            'id': self.id,
            'rule_code': self.rule_code,
            'offset_minutes': self.offset_minutes,
            'channel': self.channel,
            'template_body': self.template_body,
            'respect_quiet_hours': bool(self.respect_quiet_hours),
            'is_active': bool(self.is_active),
        }


class ScheduledReminderJob(db.Model):
    __tablename__ = 'arm_scheduled_jobs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    job_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    booking_id = db.Column(db.Integer, nullable=False, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    rule_id = db.Column(
        db.Integer,
        db.ForeignKey('arm_cadence_rules.id', ondelete='RESTRICT'),
        nullable=False,
    )
    scheduled_hour_ist = db.Column(db.Integer, nullable=False, default=10)
    channel_used = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(32), nullable=False, default='SCHEDULED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'job_ref': self.job_ref,
            'booking_id': self.booking_id,
            'customer_id': self.customer_id,
            'rule_id': self.rule_id,
            'scheduled_hour_ist': self.scheduled_hour_ist,
            'channel_used': self.channel_used,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ReminderConfirmationLog(db.Model):
    __tablename__ = 'arm_customer_responses'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    resp_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    job_id = db.Column(
        db.Integer,
        db.ForeignKey('arm_scheduled_jobs.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    action = db.Column(db.String(32), nullable=False)
    recorded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'resp_ref': self.resp_ref,
            'job_id': self.job_id,
            'action': self.action,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
        }


class CustomerReminderPreference(db.Model):
    __tablename__ = 'arm_opt_out_prefs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    customer_id = db.Column(db.Integer, nullable=False, unique=True, index=True)
    whatsapp_opt_in = db.Column(db.Boolean, nullable=False, default=True)
    sms_opt_in = db.Column(db.Boolean, nullable=False, default=True)
    quiet_start_hour = db.Column(db.Integer, nullable=False, default=21)
    quiet_end_hour = db.Column(db.Integer, nullable=False, default=8)

    def to_dict(self):
        return {
            'id': self.id,
            'customer_id': self.customer_id,
            'whatsapp_opt_in': bool(self.whatsapp_opt_in),
            'sms_opt_in': bool(self.sms_opt_in),
            'quiet_start_hour': self.quiet_start_hour,
            'quiet_end_hour': self.quiet_end_hour,
        }
