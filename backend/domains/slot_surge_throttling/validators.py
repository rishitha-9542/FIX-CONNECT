"""
FIXCONNECT - Slot Surge Throttling Validators
"""

RESCHEDULE_VOUCHER_INR = 100.0
ZERO_BOOKING_FEE_INR = 0.0


class SlotThrottleError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_gate_payload(hub_code, slot_window, max_bookings, booked_count):
    hub = (hub_code or '').strip().upper()
    window = (slot_window or '').strip()
    if not hub or not window:
        raise SlotThrottleError('Hub code and slot window are required')
    if max_bookings < 1 or booked_count < 0:
        raise SlotThrottleError('Invalid booking capacity counts')
    return hub, window


def compute_throttle_mode(booked_count, max_bookings):
    if booked_count >= max_bookings:
        return 'SHED_LOAD'
    if booked_count >= max(1, int(max_bookings * 0.8)):
        return 'SOFT_THROTTLE'
    return 'NORMAL'
