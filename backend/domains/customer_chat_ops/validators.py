"""
FIXCONNECT - Customer Chat Ops Validators
"""

VALID_PRIORITIES = {'NORMAL', 'HIGH', 'URGENT'}
VALID_THREAD_STATUSES = {'OPEN', 'WAITING_CUSTOMER', 'ESCALATED', 'RESOLVED'}


class ChatOpsError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_canned_reply(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ChatOpsError("JSON body required", 400)
    category = str(payload.get('category', 'GENERAL')).upper().strip()
    title = str(payload.get('title', '')).strip()
    body = str(payload.get('body_template', '')).strip()
    if len(title) < 3 or len(body) < 5:
        raise ChatOpsError("title and body_template are required", 400)
    return {
        'reply_code': str(payload.get('reply_code', '')).upper().strip(),
        'category': category[:32],
        'title': title[:100],
        'body_template': body,
    }
