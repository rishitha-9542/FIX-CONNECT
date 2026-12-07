"""
FIXCONNECT - SRE Disaster Recovery Service Layer
"""

from datetime import datetime, timezone
import json
import uuid

from backend.extensions import db
from backend.domains.disaster_recovery.models import (
    ServiceSloDefinition,
    CircuitBreakerState,
    DbBackupVerificationRun,
    SreIncidentRunbook,
)
from backend.domains.disaster_recovery.validators import (
    DrNotFoundError,
    DrValidationError,
    validate_backup_payload,
    validate_slo_payload,
)
from backend.domains.disaster_recovery.slo_budget_engine import (
    advance_circuit_breaker,
    evaluate_error_budget,
)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10].upper()}"


class DisasterRecoveryService:

    @staticmethod
    def create_slo(payload: dict) -> dict:
        clean = validate_slo_payload(payload)
        slo = ServiceSloDefinition(
            slo_code=_gen_ref('SLO'),
            service_name=clean['service_name'],
            target_availability_pct=clean['target_availability_pct'],
            rolling_window_days=clean['rolling_window_days'],
            status='HEALTHY',
        )
        db.session.add(slo)
        db.session.commit()
        return slo.to_dict()

    @staticmethod
    def record_slo_telemetry(slo_id: int, total_delta: int, failed_delta: int) -> dict:
        slo = db.session.get(ServiceSloDefinition, int(slo_id))
        if not slo:
            raise DrNotFoundError(f"SLO #{slo_id} not found")
        if total_delta < 0 or failed_delta < 0 or failed_delta > total_delta:
            raise DrValidationError("Invalid request/failure telemetry deltas")

        slo.total_requests += int(total_delta)
        slo.failed_requests += int(failed_delta)
        eval_res = evaluate_error_budget(slo.target_availability_pct, slo.total_requests, slo.failed_requests)
        slo.error_budget_remaining_pct = eval_res['error_budget_remaining_pct']
        slo.burn_rate = eval_res['burn_rate']
        slo.status = eval_res['status']
        db.session.commit()
        return slo.to_dict()

    @staticmethod
    def upsert_circuit_breaker(subsystem_key: str, failure_threshold: int = 5, cooldown_seconds: int = 60) -> dict:
        key = str(subsystem_key or '').strip().lower()
        if len(key) < 2:
            raise DrValidationError("subsystem_key is required")
        cb = CircuitBreakerState.query.filter_by(subsystem_key=key).first()
        if not cb:
            cb = CircuitBreakerState(
                subsystem_key=key[:64],
                failure_threshold=max(1, int(failure_threshold)),
                cooldown_seconds=max(5, int(cooldown_seconds)),
                state='CLOSED',
            )
            db.session.add(cb)
        else:
            cb.failure_threshold = max(1, int(failure_threshold))
            cb.cooldown_seconds = max(5, int(cooldown_seconds))
        db.session.commit()
        return cb.to_dict()

    @staticmethod
    def record_circuit_event(subsystem_key: str, outcome: str) -> dict:
        key = str(subsystem_key or '').strip().lower()
        cb = CircuitBreakerState.query.filter_by(subsystem_key=key).first()
        if not cb:
            raise DrNotFoundError(f"Circuit breaker '{key}' not registered")
        if str(outcome or '').upper() not in {'SUCCESS', 'FAILURE', 'PROBE'}:
            raise DrValidationError("outcome must be SUCCESS, FAILURE, or PROBE")

        new_state, fails, tripped = advance_circuit_breaker(cb.state, cb.consecutive_failures, cb.failure_threshold, outcome)
        cb.state = new_state
        cb.consecutive_failures = fails
        if tripped:
            cb.last_tripped_at = datetime.now(timezone.utc)
            cb.trip_count = (cb.trip_count or 0) + 1
        db.session.commit()
        return cb.to_dict()

    @staticmethod
    def record_backup_verification(payload: dict) -> dict:
        clean = validate_backup_payload(payload)
        rto_ok = (clean['restore_duration_sec'] / 60.0) <= float(clean['rto_target_min'])
        status = 'VERIFIED' if rto_ok else 'RTO_BREACH'

        run = DbBackupVerificationRun(
            backup_ref=_gen_ref('BKP'),
            storage_target=clean['storage_target'],
            sha256_checksum=clean['sha256_checksum'],
            size_mb=clean['size_mb'],
            restore_duration_sec=clean['restore_duration_sec'],
            rpo_target_min=clean['rpo_target_min'],
            rto_target_min=clean['rto_target_min'],
            verification_status=status,
        )
        db.session.add(run)
        db.session.commit()
        return run.to_dict()

    @staticmethod
    def create_runbook(payload: dict) -> dict:
        title = str(payload.get('title') or '').strip()
        subsystem = str(payload.get('subsystem_key') or '').strip().lower()
        steps = payload.get('steps') or []
        if len(title) < 4 or len(subsystem) < 2 or not isinstance(steps, list) or not steps:
            raise DrValidationError("title, subsystem_key, and non-empty steps list are required")

        rb = SreIncidentRunbook(
            runbook_code=_gen_ref('RBK'),
            title=title[:160],
            severity=str(payload.get('severity') or 'SEV2').strip().upper()[:16],
            subsystem_key=subsystem[:64],
            remediation_steps_json=json.dumps(steps),
        )
        db.session.add(rb)
        db.session.commit()
        return rb.to_dict()

    @staticmethod
    def execute_runbook(runbook_id: int) -> dict:
        rb = db.session.get(SreIncidentRunbook, int(runbook_id))
        if not rb:
            raise DrNotFoundError(f"Runbook #{runbook_id} not found")
        rb.execution_count = (rb.execution_count or 0) + 1
        rb.last_executed_at = datetime.now(timezone.utc)
        db.session.commit()
        return rb.to_dict()

    @staticmethod
    def get_resilience_overview() -> dict:
        slos = ServiceSloDefinition.query.order_by(ServiceSloDefinition.id.desc()).all()
        breakers = CircuitBreakerState.query.order_by(CircuitBreakerState.id.desc()).all()
        backups = DbBackupVerificationRun.query.order_by(DbBackupVerificationRun.id.desc()).all()
        runbooks = SreIncidentRunbook.query.order_by(SreIncidentRunbook.id.desc()).all()

        return {
            'total_slos': len(slos),
            'breached_slos': sum(1 for s in slos if s.status == 'BUDGET_EXHAUSTED'),
            'open_circuit_breakers': sum(1 for c in breakers if c.state == 'OPEN'),
            'verified_backups': sum(1 for b in backups if b.verification_status == 'VERIFIED'),
            'slos': [s.to_dict() for s in slos[:10]],
            'circuit_breakers': [c.to_dict() for c in breakers[:10]],
            'backups': [b.to_dict() for b in backups[:10]],
            'runbooks': [r.to_dict() for r in runbooks[:10]],
        }
