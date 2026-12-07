"""
FIXCONNECT - Appointment Reminders REST Blueprint (/api/appointment-reminders)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.appointment_reminders.service import AppointmentReminderService
from backend.domains.appointment_reminders.validators import ReminderError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

appointment_reminders_bp = Blueprint(
    'appointment_reminders',
    __name__,
    url_prefix='/api/appointment-reminders',
)


def _handle_arm_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ReminderError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@appointment_reminders_bp.route('/overview', methods=['GET'])
@login_required
@_handle_arm_errors
def get_overview():
    return api_success(data=AppointmentReminderService.get_overview())


@appointment_reminders_bp.route('/rules', methods=['POST'])
@admin_required
@_handle_arm_errors
def create_rule():
    payload = request.get_json(silent=True) or {}
    res = AppointmentReminderService.create_rule(
        offset_minutes=int(payload.get('offset_minutes', 120)),
        channel=payload.get('channel', 'WHATSAPP'),
        template_body=payload.get('template_body', ''),
        respect_quiet=bool(payload.get('respect_quiet_hours', True)),
        rule_code=payload.get('rule_code', ''),
    )
    return api_success(data=res, message=f"Cadence rule {res['rule_code']} saved", status_code=201)


@appointment_reminders_bp.route('/preferences', methods=['POST'])
@login_required
@_handle_arm_errors
def set_preferences():
    payload = request.get_json(silent=True) or {}
    res = AppointmentReminderService.set_customer_preference(
        customer_id=int(payload.get('customer_id', 0)),
        whatsapp_opt_in=bool(payload.get('whatsapp_opt_in', True)),
        sms_opt_in=bool(payload.get('sms_opt_in', True)),
    )
    return api_success(data=res, message="Reminder preferences saved", status_code=201)


@appointment_reminders_bp.route('/dispatch', methods=['POST'])
@login_required
@_handle_arm_errors
def dispatch_reminder():
    payload = request.get_json(silent=True) or {}
    res = AppointmentReminderService.dispatch_reminder(
        booking_id=int(payload.get('booking_id', 0)),
        customer_id=int(payload.get('customer_id', 0)),
        rule_id=int(payload.get('rule_id', 0)),
        current_hour_ist=int(payload.get('current_hour_ist', 10)),
    )
    return api_success(data=res, message="Reminder processed", status_code=201)


@appointment_reminders_bp.route('/jobs/<int:job_id>/confirm', methods=['POST'])
@login_required
@_handle_arm_errors
def confirm_slot(job_id):
    payload = request.get_json(silent=True) or {}
    res = AppointmentReminderService.confirm_slot(job_id, payload.get('action', 'CONFIRMED'))
    return api_success(data=res, message="Slot response recorded")
