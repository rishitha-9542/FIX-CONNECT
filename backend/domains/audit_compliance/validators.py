"""
FIXCONNECT - Audit Compliance Validators
"""

VALID_PURGE_ACTIONS = {'ANONYMIZE', 'HARD_DELETE', 'ARCHIVE'}
VALID_DSAR_TYPES = {'EXPORT', 'ERASURE', 'RECTIFY'}
VALID_DSAR_STATUSES = {'SUBMITTED', 'APPROVED', 'COMPLETED', 'REJECTED_LEGAL_HOLD'}


class AuditComplianceError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_policy_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise AuditComplianceError("JSON body required", 400)
    cat = str(payload.get('data_category', '')).upper().strip()
    act = str(payload.get('purge_action', 'ANONYMIZE')).upper().strip()
    if not cat or act not in VALID_PURGE_ACTIONS:
        raise AuditComplianceError("Valid data_category and purge_action required", 400)
    try:
        days = int(payload.get('retention_days', 365))
    except (TypeError, ValueError) as exc:
        raise AuditComplianceError("retention_days must be an integer", 400) from exc
    if days < 30 or days > 3650:
        raise AuditComplianceError("retention_days must be between 30 and 3650", 422)
    return {
        'policy_code': str(payload.get('policy_code', '')).upper().strip(),
        'data_category': cat[:48],
        'retention_days': days,
        'purge_action': act,
    }
