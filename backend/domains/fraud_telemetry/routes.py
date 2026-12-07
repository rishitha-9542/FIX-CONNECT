"""
FIXCONNECT - Fraud Telemetry REST Blueprint (/api/fraud-telemetry)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.fraud_telemetry.service import FraudTelemetryService
from backend.domains.fraud_telemetry.validators import FraudTelemetryError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

fraud_telemetry_bp = Blueprint(
    'fraud_telemetry',
    __name__,
    url_prefix='/api/fraud-telemetry',
)


def _handle_frd_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except FraudTelemetryError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@fraud_telemetry_bp.route('/overview', methods=['GET'])
@admin_required
@_handle_frd_errors
def get_overview():
    return api_success(data=FraudTelemetryService.get_overview())


@fraud_telemetry_bp.route('/rules', methods=['POST'])
@admin_required
@_handle_frd_errors
def create_rule():
    payload = request.get_json(silent=True) or {}
    res = FraudTelemetryService.create_rule(payload)
    return api_success(data=res, message=f"Velocity rule {res['rule_code']} saved", status_code=201)


@fraud_telemetry_bp.route('/devices', methods=['POST'])
@login_required
@_handle_frd_errors
def register_device():
    payload = request.get_json(silent=True) or {}
    res = FraudTelemetryService.register_device(
        fingerprint_hash=payload.get('fingerprint_hash', ''),
        user_id=int(payload.get('user_id', 0)),
        ip_prefix=payload.get('ip_prefix', ''),
        ua_family=payload.get('user_agent_family', ''),
        block=bool(payload.get('is_blocked', False)),
    )
    return api_success(data=res, message="Device fingerprint recorded", status_code=201)


@fraud_telemetry_bp.route('/evaluate', methods=['POST'])
@login_required
@_handle_frd_errors
def evaluate_event():
    payload = request.get_json(silent=True) or {}
    res = FraudTelemetryService.evaluate_event(
        entity_type=payload.get('entity_type', ''),
        entity_id=int(payload.get('entity_id', 0)),
        metric_name=payload.get('metric_name', ''),
        events_in_window=int(payload.get('events_in_window', 0)),
        fingerprint_hash=payload.get('fingerprint_hash'),
        payout_amount_inr=float(payload.get('payout_amount_inr', 0.0)),
    )
    return api_success(data=res, message="Telemetry evaluated", status_code=201)


@fraud_telemetry_bp.route('/signals/<int:signal_id>/resolve', methods=['POST'])
@admin_required
@_handle_frd_errors
def resolve_signal(signal_id):
    payload = request.get_json(silent=True) or {}
    res = FraudTelemetryService.resolve_signal(signal_id, payload.get('status', 'CLEARED'))
    return api_success(data=res, message="Anomaly signal updated")
