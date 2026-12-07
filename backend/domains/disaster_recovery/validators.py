"""
FIXCONNECT - SRE Resilience & Disaster Recovery Validators
"""

import re


SHA256_RE = re.compile(r'^[a-fA-F0-9]{64}$')


class DisasterRecoveryError(Exception):
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class DrValidationError(DisasterRecoveryError):
    status_code = 422


class DrNotFoundError(DisasterRecoveryError):
    status_code = 404


def validate_slo_payload(data: dict) -> dict:
    service = str(data.get('service_name') or '').strip()
    if len(service) < 2:
        raise DrValidationError("service_name is required")
    target = float(data.get('target_availability_pct', 99.9))
    if target < 90.0 or target > 99.999:
        raise DrValidationError("target_availability_pct must be between 90.0 and 99.999")
    window = int(data.get('rolling_window_days', 30))
    if window < 1 or window > 90:
        raise DrValidationError("rolling_window_days must be between 1 and 90")
    return {'service_name': service[:80], 'target_availability_pct': target, 'rolling_window_days': window}


def validate_backup_payload(data: dict) -> dict:
    target = str(data.get('storage_target') or '').strip()
    checksum = str(data.get('sha256_checksum') or '').strip().lower()
    if len(target) < 3:
        raise DrValidationError("storage_target is required")
    if not SHA256_RE.match(checksum):
        raise DrValidationError("sha256_checksum must be a 64-character hex SHA-256 digest")

    size_mb = float(data.get('size_mb', 0.0))
    restore_sec = float(data.get('restore_duration_sec', 0.0))
    if size_mb <= 0.0 or restore_sec <= 0.0:
        raise DrValidationError("size_mb and restore_duration_sec must be positive")

    return {
        'storage_target': target[:120],
        'sha256_checksum': checksum,
        'size_mb': round(size_mb, 2),
        'restore_duration_sec': round(restore_sec, 1),
        'rpo_target_min': max(1, int(data.get('rpo_target_min', 15))),
        'rto_target_min': max(1, int(data.get('rto_target_min', 30))),
    }
