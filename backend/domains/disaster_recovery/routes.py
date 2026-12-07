"""
FIXCONNECT - SRE Resilience, Circuit Breakers & Disaster Recovery REST Blueprint (/api/disaster-recovery)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.disaster_recovery.service import DisasterRecoveryService
from backend.domains.disaster_recovery.validators import DisasterRecoveryError
from backend.middleware.auth_middleware import admin_required
from backend.utils.response import api_error, api_success

disaster_recovery_bp = Blueprint(
    'disaster_recovery',
    __name__,
    url_prefix='/api/disaster-recovery',
)


def _handle_dr_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except DisasterRecoveryError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@disaster_recovery_bp.route('/overview', methods=['GET'])
@admin_required
@_handle_dr_errors
def get_overview():
    return api_success(data=DisasterRecoveryService.get_resilience_overview())


@disaster_recovery_bp.route('/slos', methods=['POST'])
@admin_required
@_handle_dr_errors
def create_slo():
    payload = request.get_json(silent=True) or {}
    res = DisasterRecoveryService.create_slo(payload)
    return api_success(data=res, message="SLO registered", status_code=201)


@disaster_recovery_bp.route('/slos/<int:slo_id>/telemetry', methods=['POST'])
@admin_required
@_handle_dr_errors
def update_slo_telemetry(slo_id):
    payload = request.get_json(silent=True) or {}
    res = DisasterRecoveryService.record_slo_telemetry(
        slo_id,
        int(payload.get('total_delta', 0)),
        int(payload.get('failed_delta', 0)),
    )
    return api_success(data=res, message="SLO telemetry recorded")


@disaster_recovery_bp.route('/circuit-breakers', methods=['POST'])
@admin_required
@_handle_dr_errors
def register_circuit_breaker():
    payload = request.get_json(silent=True) or {}
    res = DisasterRecoveryService.upsert_circuit_breaker(
        payload.get('subsystem_key'),
        payload.get('failure_threshold', 5),
        payload.get('cooldown_seconds', 60),
    )
    return api_success(data=res, message="Circuit breaker configured", status_code=201)


@disaster_recovery_bp.route('/circuit-breakers/<subsystem_key>/event', methods=['POST'])
@admin_required
@_handle_dr_errors
def trigger_circuit_event(subsystem_key):
    payload = request.get_json(silent=True) or {}
    res = DisasterRecoveryService.record_circuit_event(subsystem_key, payload.get('outcome'))
    return api_success(data=res, message="Circuit breaker state updated")


@disaster_recovery_bp.route('/backups/verify', methods=['POST'])
@admin_required
@_handle_dr_errors
def record_backup_verification():
    payload = request.get_json(silent=True) or {}
    res = DisasterRecoveryService.record_backup_verification(payload)
    return api_success(data=res, message="Backup manifest verified", status_code=201)


@disaster_recovery_bp.route('/runbooks', methods=['POST'])
@admin_required
@_handle_dr_errors
def create_runbook():
    payload = request.get_json(silent=True) or {}
    res = DisasterRecoveryService.create_runbook(payload)
    return api_success(data=res, message="Incident runbook saved", status_code=201)


@disaster_recovery_bp.route('/runbooks/<int:runbook_id>/execute', methods=['POST'])
@admin_required
@_handle_dr_errors
def execute_runbook(runbook_id):
    res = DisasterRecoveryService.execute_runbook(runbook_id)
    return api_success(data=res, message="Runbook execution logged")
