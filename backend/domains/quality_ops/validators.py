"""
FIXCONNECT - Quality Operations Domain Validators
"""

import re
from backend.domains.quality_ops.models import CAPA_SEVERITIES, CAPA_STATUSES

TEMPLATE_CODE_RE = re.compile(r'^[A-Z0-9][A-Z0-9_-]{2,47}$')

CAPA_TRANSITIONS = {
    'OPEN': {'ROOT_CAUSE_ASSIGNED', 'REWORK_IN_PROGRESS', 'ESCALATED'},
    'ROOT_CAUSE_ASSIGNED': {'REWORK_IN_PROGRESS', 'ESCALATED'},
    'REWORK_IN_PROGRESS': {'RE_INSPECT_PENDING', 'ESCALATED'},
    'RE_INSPECT_PENDING': {'VERIFIED_CLOSED', 'REWORK_IN_PROGRESS', 'ESCALATED'},
    'ESCALATED': {'REWORK_IN_PROGRESS', 'RE_INSPECT_PENDING', 'VERIFIED_CLOSED'},
    'VERIFIED_CLOSED': set(),
}


class QualityOpsError(Exception):
    status_code = 400

    def __init__(self, message: str, errors=None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        self.errors = errors
        if status_code is not None:
            self.status_code = status_code


class QualityValidationError(QualityOpsError):
    status_code = 400


class QualityNotFoundError(QualityOpsError):
    status_code = 404


class QualityStateError(QualityOpsError):
    status_code = 409


def validate_template_code(code: str | None) -> str:
    cleaned = str(code or '').strip().upper()
    if not TEMPLATE_CODE_RE.match(cleaned):
        raise QualityValidationError("template_code must be 3-48 uppercase alphanumeric/hyphen/underscore chars.")
    return cleaned


def validate_checklist_items(items) -> list[dict]:
    if not isinstance(items, list) or not items:
        raise QualityValidationError("checklist_items must be a non-empty array of checklist rules.")
    cleaned = []
    seen_ids = set()
    for idx, item in enumerate(items):
        if not isinstance(item, dict):
            raise QualityValidationError(f"Checklist item at index {idx} must be an object.")
        item_id = str(item.get('item_id') or '').strip().upper()
        desc = str(item.get('desc') or item.get('description') or '').strip()
        if not item_id or len(item_id) > 32:
            raise QualityValidationError(f"Checklist item at index {idx} must have valid item_id.")
        if item_id in seen_ids:
            raise QualityValidationError(f"Duplicate checklist item_id '{item_id}'.")
        if len(desc) < 5:
            raise QualityValidationError(f"Checklist item '{item_id}' description must be >= 5 characters.")
        seen_ids.add(item_id)
        cleaned.append({
            'item_id': item_id,
            'desc': desc,
            'mandatory': bool(item.get('mandatory', True)),
        })
    return cleaned


def validate_capa_transition(current_status: str, next_status: str) -> str:
    target = str(next_status or '').strip().upper()
    if target not in CAPA_STATUSES:
        raise QualityValidationError(f"Unknown CAPA status '{next_status}'.")
    if target not in CAPA_TRANSITIONS.get(current_status, set()):
        raise QualityStateError(f"CAPA transition '{current_status}' -> '{target}' is not allowed.")
    return target


def validate_severity(severity: str | None) -> str:
    norm = str(severity or 'MAJOR').strip().upper()
    if norm not in CAPA_SEVERITIES:
        raise QualityValidationError(f"Invalid severity '{severity}'. Allowed: {', '.join(CAPA_SEVERITIES)}.")
    return norm
