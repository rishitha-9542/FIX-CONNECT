"""
FIXCONNECT - Settlement Disputes Validators
"""

VALID_DISPUTE_CATEGORIES = {
    'COMMISSION_ERROR',
    'PENALTY_WAIVER',
    'TRAVEL_ALLOWANCE',
    'PARTS_REIMBURSEMENT',
}


class SettlementDisputeError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_dispute_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise SettlementDisputeError("JSON body required", 400)
    cat = str(payload.get('dispute_category', 'COMMISSION_ERROR')).upper().strip()
    if cat not in VALID_DISPUTE_CATEGORIES:
        raise SettlementDisputeError(f"Unsupported dispute_category '{cat}'", 400)
    try:
        tech_id = int(payload.get('technician_id', 0))
        booking_id = int(payload.get('booking_id', 0))
        amt = float(payload.get('claimed_amount_inr', 0.0))
    except (TypeError, ValueError) as exc:
        raise SettlementDisputeError("technician_id, booking_id, and claimed_amount_inr must be numeric", 400) from exc
    if tech_id <= 0 or booking_id <= 0 or amt <= 0:
        raise SettlementDisputeError("Positive technician_id, booking_id, and claimed_amount_inr required", 422)
    return {
        'technician_id': tech_id,
        'booking_id': booking_id,
        'dispute_category': cat,
        'claimed_amount_inr': round(amt, 2),
    }
