"""
FIXCONNECT - Service Checklists Input Validation
"""

VALID_SERVICE_TYPES = {'DIAGNOSTIC', 'PREVENTIVE_MAINTENANCE', 'REPAIR', 'INSTALLATION'}


class ChecklistDomainError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_template_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ChecklistDomainError("JSON body required", 400)
    category = str(payload.get('device_category', '')).upper().strip()
    svc_type = str(payload.get('service_type', 'REPAIR')).upper().strip()
    title = str(payload.get('title', '')).strip()
    if not category or len(title) < 4:
        raise ChecklistDomainError("device_category and title (>=4 chars) are required", 400)
    if svc_type not in VALID_SERVICE_TYPES:
        raise ChecklistDomainError(f"Unsupported service_type '{svc_type}'", 400)
    try:
        mins = int(payload.get('estimated_minutes', 45))
    except (TypeError, ValueError) as exc:
        raise ChecklistDomainError("estimated_minutes must be an integer", 400) from exc
    if mins <= 0:
        raise ChecklistDomainError("estimated_minutes must be positive", 422)
    return {
        'template_code': str(payload.get('template_code', '')).upper().strip(),
        'device_category': category[:48],
        'service_type': svc_type,
        'title': title[:120],
        'estimated_minutes': mins,
        'steps': payload.get('steps') or [],
    }
