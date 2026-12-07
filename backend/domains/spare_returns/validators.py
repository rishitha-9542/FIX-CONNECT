"""
FIXCONNECT - Spare Returns Validators
"""

VALID_REASONS = {'UNUSED_JOB_CANCELLED', 'DEFECTIVE_DOA', 'WRONG_SPEC'}
VALID_GRADES = {'A_SEALED', 'B_OPEN_BOX', 'DAMAGED'}


class SpareReturnsError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_rma_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise SpareReturnsError("JSON body required", 400)
    sku = str(payload.get('sku_code', '')).upper().strip()
    reason = str(payload.get('return_reason', 'UNUSED_JOB_CANCELLED')).upper().strip()
    if len(sku) < 3 or reason not in VALID_REASONS:
        raise SpareReturnsError("Valid sku_code and return_reason required", 400)
    try:
        tech_id = int(payload.get('technician_id', 0))
        qty = int(payload.get('qty_returned', 0))
        unit_cost = float(payload.get('original_unit_cost_inr', 0.0))
    except (TypeError, ValueError) as exc:
        raise SpareReturnsError("technician_id, qty_returned, and unit_cost must be numeric", 400) from exc
    if tech_id <= 0 or qty <= 0 or unit_cost <= 0:
        raise SpareReturnsError("technician_id, qty_returned, and original_unit_cost_inr must be positive", 422)
    return {
        'technician_id': tech_id,
        'sku_code': sku[:40],
        'qty_returned': qty,
        'original_unit_cost_inr': round(unit_cost, 2),
        'return_reason': reason,
    }
