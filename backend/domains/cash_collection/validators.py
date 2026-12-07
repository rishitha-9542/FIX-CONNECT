"""
FIXCONNECT - Cash Collection Validators
"""

VALID_DEPOSIT_CHANNELS = {'UPI_QR', 'CMS_BANK', 'BRANCH'}


class CashCollectionError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_collection_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise CashCollectionError("JSON body required", 400)
    try:
        booking_id = int(payload.get('booking_id', 0))
        tech_id = int(payload.get('technician_id', 0))
        amount = float(payload.get('amount_inr', 0.0))
    except (TypeError, ValueError) as exc:
        raise CashCollectionError("booking_id, technician_id, and amount_inr must be numeric", 400) from exc
    if booking_id <= 0 or tech_id <= 0 or amount <= 0:
        raise CashCollectionError("booking_id, technician_id, and amount_inr must be positive", 422)
    return {'booking_id': booking_id, 'technician_id': tech_id, 'amount_inr': round(amount, 2)}
