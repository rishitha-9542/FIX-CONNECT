"""
FIXCONNECT - SRE Resilience & Disaster Recovery ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class ServiceSloDefinition(db.Model):
    __tablename__ = 'dr_slo_definitions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    slo_code = db.Column(db.String(48), nullable=False, unique=True, index=True)
    service_name = db.Column(db.String(80), nullable=False, index=True)
    target_availability_pct = db.Column(db.Float, nullable=False, default=99.9)
    rolling_window_days = db.Column(db.Integer, nullable=False, default=30)
    total_requests = db.Column(db.Integer, nullable=False, default=0)
    failed_requests = db.Column(db.Integer, nullable=False, default=0)
    error_budget_remaining_pct = db.Column(db.Float, nullable=False, default=100.0)
    burn_rate = db.Column(db.Float, nullable=False, default=0.0)
    status = db.Column(db.String(24), nullable=False, default='HEALTHY', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'slo_code': self.slo_code,
            'service_name': self.service_name,
            'target_availability_pct': float(self.target_availability_pct),
            'rolling_window_days': self.rolling_window_days,
            'total_requests': self.total_requests,
            'failed_requests': self.failed_requests,
            'error_budget_remaining_pct': round(float(self.error_budget_remaining_pct), 2),
            'burn_rate': round(float(self.burn_rate), 3),
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class CircuitBreakerState(db.Model):
    __tablename__ = 'dr_circuit_breakers'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    subsystem_key = db.Column(db.String(64), nullable=False, unique=True, index=True)
    failure_threshold = db.Column(db.Integer, nullable=False, default=5)
    consecutive_failures = db.Column(db.Integer, nullable=False, default=0)
    cooldown_seconds = db.Column(db.Integer, nullable=False, default=60)
    state = db.Column(db.String(16), nullable=False, default='CLOSED', index=True)  # CLOSED, OPEN, HALF_OPEN
    last_tripped_at = db.Column(db.DateTime, nullable=True)
    trip_count = db.Column(db.Integer, nullable=False, default=0)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def to_dict(self):
        return {
            'id': self.id,
            'subsystem_key': self.subsystem_key,
            'failure_threshold': self.failure_threshold,
            'consecutive_failures': self.consecutive_failures,
            'cooldown_seconds': self.cooldown_seconds,
            'state': self.state,
            'last_tripped_at': self.last_tripped_at.isoformat() if self.last_tripped_at else None,
            'trip_count': self.trip_count,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class DbBackupVerificationRun(db.Model):
    __tablename__ = 'dr_backup_runs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    backup_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    storage_target = db.Column(db.String(120), nullable=False)
    sha256_checksum = db.Column(db.String(64), nullable=False)
    size_mb = db.Column(db.Float, nullable=False)
    restore_duration_sec = db.Column(db.Float, nullable=False)
    rpo_target_min = db.Column(db.Integer, nullable=False, default=15)
    rto_target_min = db.Column(db.Integer, nullable=False, default=30)
    verification_status = db.Column(db.String(24), nullable=False, default='VERIFIED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'backup_ref': self.backup_ref,
            'storage_target': self.storage_target,
            'sha256_checksum': self.sha256_checksum,
            'size_mb': round(float(self.size_mb), 2),
            'restore_duration_sec': round(float(self.restore_duration_sec), 1),
            'rpo_target_min': self.rpo_target_min,
            'rto_target_min': self.rto_target_min,
            'verification_status': self.verification_status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class SreIncidentRunbook(db.Model):
    __tablename__ = 'dr_incident_runbooks'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    runbook_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    title = db.Column(db.String(160), nullable=False)
    severity = db.Column(db.String(16), nullable=False, default='SEV2', index=True)
    subsystem_key = db.Column(db.String(64), nullable=False)
    remediation_steps_json = db.Column(db.Text, nullable=False)
    execution_count = db.Column(db.Integer, nullable=False, default=0)
    last_executed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'runbook_code': self.runbook_code,
            'title': self.title,
            'severity': self.severity,
            'subsystem_key': self.subsystem_key,
            'remediation_steps_json': self.remediation_steps_json,
            'execution_count': self.execution_count,
            'last_executed_at': self.last_executed_at.isoformat() if self.last_executed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
