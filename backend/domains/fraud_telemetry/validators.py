"""
FIXCONNECT - Fraud Telemetry Validators
"""

VALID_SCOPES = {'CUSTOMER', 'TECHNICIAN', 'BOOKING', 'PAYMENT'}
VALID_BREACH_ACTIONS = {'FLAG', 'CHALLENGE', 'AUTO_HOLD'}
VALID_SIGNAL_STATUSES = {'OPEN', 'CONFIRMED_FRAUD', 'FALSE_POSITIVE', 'CLEARED'}


class FraudTelemetryError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_velocity_rule(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise FraudTelemetryError("JSON body required", 400)
    scope = str(payload.get('entity_scope', 'BOOKING')).upper().strip()
    metric = str(payload.get('metric_name', '')).strip()
    action = str(payload.get('action_on_breach', 'FLAG')).upper().strip()
    if scope not in VALID_SCOPES or not metric:
        raise FraudTelemetryError("Valid entity_scope and metric_name are required", 400)
    if action not in VALID_BREACH_ACTIONS:
        raise FraudTelemetryError(f"Unsupported action_on_breach '{action}'", 400)
    try:
        max_events = int(payload.get('max_events_per_hour', 5))
        weight = float(payload.get('risk_weight', 25.0))
    except (TypeError, ValueError) as exc:
        raise FraudTelemetryError("max_events_per_hour and risk_weight must be numeric", 400) from exc
    if max_events <= 0 or not (1.0 <= weight <= 100.0):
        raise FraudTelemetryError("Invalid threshold or weight range", 422)
    return {
        'rule_code': str(payload.get('rule_code', '')).upper().strip(),
        'entity_scope': scope,
        'metric_name': metric[:64],
        'max_events_per_hour': max_events,
        'risk_weight': round(weight, 2),
        'action_on_breach': action,
        'is_active': bool(payload.get('is_active', True)),
    }
