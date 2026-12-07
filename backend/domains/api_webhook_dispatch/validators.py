"""
FIXCONNECT - Webhook HMAC-SHA256 Signer & Exponential Backoff Calculator
"""

import hashlib
import hmac

MAX_DELIVERY_ATTEMPTS = 3


class WebhookDispatchError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def sign_webhook_payload(secret: str, payload_json: str) -> str:
    mac = hmac.new(secret.encode('utf-8'), payload_json.encode('utf-8'), hashlib.sha256).hexdigest()
    return f"sha256={mac}"


def compute_backoff_seconds(attempt_count: int) -> int:
    return min(3600, 30 * (2 ** max(0, int(attempt_count) - 1)))
