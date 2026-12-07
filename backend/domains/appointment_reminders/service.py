"""
FIXCONNECT - Appointment Reminders Business Service
"""

import uuid

from backend.domains.appointment_reminders.models import (
    CustomerReminderPreference,
    ReminderCadenceRule,
    ReminderConfirmationLog,
    ScheduledReminderJob,
)
from backend.domains.appointment_reminders.validators import (
    VALID_CHANNELS,
    ReminderError,
    is_in_quiet_hours,
    select_effective_channel,
)
from backend.extensions import db


class AppointmentReminderService:

    @staticmethod
    def get_overview() -> dict:
        rules = ReminderCadenceRule.query.order_by(ReminderCadenceRule.offset_minutes.desc()).all()
        jobs = ScheduledReminderJob.query.order_by(ScheduledReminderJob.id.desc()).limit(50).all()
        return {
            'kpis': {
                'active_cadence_rules': sum(1 for r in rules if r.is_active),
                'dispatched_reminders': sum(1 for j in jobs if j.status == 'DISPATCHED'),
                'deferred_quiet_hours': sum(1 for j in jobs if j.status == 'DEFERRED_QUIET_HOURS'),
                'customer_confirmed': sum(1 for j in jobs if j.status == 'CONFIRMED'),
            },
            'rules': [r.to_dict() for r in rules],
            'jobs': [j.to_dict() for j in jobs],
        }

    @staticmethod
    def create_rule(offset_minutes: int, channel: str, template_body: str, respect_quiet: bool = True, rule_code: str = '') -> dict:
        ch = str(channel or 'WHATSAPP').upper().strip()
        if ch not in VALID_CHANNELS or len(str(template_body or '').strip()) < 5:
            raise ReminderError("Valid channel and template_body required", 400)
        code = str(rule_code or '').upper().strip() or f"REM-{ch[:3]}-{uuid.uuid4().hex[:4].upper()}"
        rule = ReminderCadenceRule(
            rule_code=code,
            offset_minutes=max(5, int(offset_minutes)),
            channel=ch,
            template_body=str(template_body).strip()[:240],
            respect_quiet_hours=bool(respect_quiet),
            is_active=True,
        )
        db.session.add(rule)
        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def set_customer_preference(customer_id: int, whatsapp_opt_in: bool, sms_opt_in: bool) -> dict:
        if customer_id <= 0:
            raise ReminderError("Positive customer_id required", 400)
        pref = CustomerReminderPreference.query.filter_by(customer_id=customer_id).first()
        if not pref:
            pref = CustomerReminderPreference(customer_id=customer_id)
            db.session.add(pref)
        pref.whatsapp_opt_in = bool(whatsapp_opt_in)
        pref.sms_opt_in = bool(sms_opt_in)
        db.session.commit()
        return pref.to_dict()

    @staticmethod
    def dispatch_reminder(booking_id: int, customer_id: int, rule_id: int, current_hour_ist: int = 10) -> dict:
        rule = db.session.get(ReminderCadenceRule, rule_id)
        if not rule or not rule.is_active:
            raise ReminderError("Active cadence rule not found", 404)
        pref = CustomerReminderPreference.query.filter_by(customer_id=customer_id).first()
        wa_ok = pref.whatsapp_opt_in if pref else True
        sms_ok = pref.sms_opt_in if pref else True
        q_start = pref.quiet_start_hour if pref else 21
        q_end = pref.quiet_end_hour if pref else 8

        eff_channel = select_effective_channel(rule.channel, wa_ok, sms_ok)
        if rule.respect_quiet_hours and eff_channel != 'IN_APP' and is_in_quiet_hours(current_hour_ist, q_start, q_end):
            status = 'DEFERRED_QUIET_HOURS'
        else:
            status = 'DISPATCHED'

        job = ScheduledReminderJob(
            job_ref=f"REM-{uuid.uuid4().hex[:10].upper()}",
            booking_id=booking_id,
            customer_id=customer_id,
            rule_id=rule.id,
            scheduled_hour_ist=int(current_hour_ist) % 24,
            channel_used=eff_channel,
            status=status,
        )
        db.session.add(job)
        db.session.commit()
        return job.to_dict()

    @staticmethod
    def confirm_slot(job_id: int, action: str = 'CONFIRMED') -> dict:
        job = db.session.get(ScheduledReminderJob, job_id)
        if not job:
            raise ReminderError("Reminder job not found", 404)
        act = str(action or 'CONFIRMED').upper().strip()
        if act not in {'CONFIRMED', 'RESCHEDULE_REQUESTED'}:
            raise ReminderError("action must be CONFIRMED or RESCHEDULE_REQUESTED", 400)
        log = ReminderConfirmationLog(resp_ref=f"RSP-{uuid.uuid4().hex[:10].upper()}", job_id=job.id, action=act)
        if act == 'CONFIRMED':
            job.status = 'CONFIRMED'
        db.session.add(log)
        db.session.commit()
        return {'job': job.to_dict(), 'response': log.to_dict()}
