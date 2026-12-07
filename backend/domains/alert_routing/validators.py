"""
FIXCONNECT - Alert Routing Validators
"""

VALID_SEVERITIES = {'SEV1', 'SEV2', 'SEV3'}
VALID_CHANNELS = {'SLACK', 'PAGERDUTY', 'SMS', 'WEBHOOK'}


class AlertRoutingError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_policy_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise AlertRoutingError("JSON body required", 400)
    domain = str(payload.get('service_domain', '')).upper().strip()
    sev = str(payload.get('severity', 'SEV2')).upper().strip()
    ch = str(payload.get('primary_channel', 'SLACK')).upper().strip()
    if not domain or sev not in VALID_SEVERITIES or ch not in VALID_CHANNELS:
        raise AlertRoutingError("Valid service_domain, severity, and primary_channel required", 400)
    timeout = int(payload.get('ack_timeout_mins', 10))
    if timeout < 1 or timeout > 180:
        raise AlertRoutingError("ack_timeout_mins must be within [1, 180]", 422)
    return {
        'policy_code': str(payload.get('policy_code', '')).upper().strip(),
        'service_domain': domain[:48],
        'severity': sev,
        'primary_channel': ch,
        'ack_timeout_mins': timeout,
    }
