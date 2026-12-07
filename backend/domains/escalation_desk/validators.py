"""
FIXCONNECT - Escalation Desk Validators
"""

VALID_CHANNELS = {'APP', 'CONSUMER_FORUM', 'SOCIAL', 'EMAIL'}
VALID_SEVERITIES = {'P1', 'P2', 'P3'}
VALID_RCA_CATEGORIES = {'TECHNICIAN_CONDUCT', 'BILLING_DISPUTE', 'REPEAT_FAULT', 'PARTS_DELAY'}
MAX_GOODWILL_CAP_BY_SEVERITY = {'P1': 2500.0, 'P2': 1000.0, 'P3': 500.0}


class EscalationDeskError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_ticket_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise EscalationDeskError("JSON body required", 400)
    ch = str(payload.get('channel', 'APP')).upper().strip()
    sev = str(payload.get('severity', 'P2')).upper().strip()
    summary = str(payload.get('summary', '')).strip()
    if ch not in VALID_CHANNELS or sev not in VALID_SEVERITIES or len(summary) < 5:
        raise EscalationDeskError("Valid channel, severity, and summary (>=5 chars) required", 400)
    try:
        booking_id = int(payload.get('booking_id', 0))
        cust_id = int(payload.get('customer_id', 0))
    except (TypeError, ValueError) as exc:
        raise EscalationDeskError("booking_id and customer_id must be integers", 400) from exc
    if booking_id <= 0 or cust_id <= 0:
        raise EscalationDeskError("booking_id and customer_id must be positive", 422)
    return {'booking_id': booking_id, 'customer_id': cust_id, 'channel': ch, 'severity': sev, 'summary': summary[:240]}
