"""
FIXCONNECT - Appointment Reminders Quiet-Hours & Fallback Engine
"""

VALID_CHANNELS = {'WHATSAPP', 'SMS', 'IN_APP'}


class ReminderError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def is_in_quiet_hours(hour_ist: int, quiet_start: int = 21, quiet_end: int = 8) -> bool:
    h = int(hour_ist) % 24
    if quiet_start > quiet_end:
        return h >= quiet_start or h < quiet_end
    return quiet_start <= h < quiet_end


def select_effective_channel(preferred: str, whatsapp_opt_in: bool, sms_opt_in: bool) -> str:
    if preferred == 'WHATSAPP' and whatsapp_opt_in:
        return 'WHATSAPP'
    if preferred in ('WHATSAPP', 'SMS') and sms_opt_in:
        return 'SMS'
    return 'IN_APP'
