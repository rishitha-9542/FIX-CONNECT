"""
FIXCONNECT - Escrow Split Settlement Validators & Exceptions
"""


class EscrowSettlementError(Exception):
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class SettlementValidationError(EscrowSettlementError):
    status_code = 422


class SettlementNotFoundError(EscrowSettlementError):
    status_code = 404


def validate_split_payload(data: dict) -> dict:
    booking_id = str(data.get('booking_id') or '').strip()
    if len(booking_id) < 3:
        raise SettlementValidationError("booking_id is required")
    try:
        tech_id = int(data.get('technician_id'))
        gross = round(float(data.get('gross_collected_inr')), 2)
        parts_split = round(float(data.get('parts_supplier_split_inr', 0.0)), 2)
        commission_pct = float(data.get('platform_commission_pct', 10.0))
        holdback_pct = float(data.get('holdback_pct', 5.0))
    except (TypeError, ValueError) as exc:
        raise SettlementValidationError("Numeric settlement amounts and rates are required") from exc

    if tech_id < 1 or gross <= 0.0 or parts_split < 0.0:
        raise SettlementValidationError("technician_id and gross_collected_inr must be positive")
    if parts_split > gross * 0.75:
        raise SettlementValidationError("parts_supplier_split_inr cannot exceed 75% of gross amount")
    if not (0.0 <= commission_pct <= 25.0) or not (0.0 <= holdback_pct <= 15.0):
        raise SettlementValidationError("Commission (0-25%) and holdback (0-15%) out of bounds")

    return {
        'booking_id': booking_id[:32],
        'technician_id': tech_id,
        'gross_collected_inr': gross,
        'parts_supplier_split_inr': parts_split,
        'platform_commission_pct': commission_pct,
        'holdback_pct': holdback_pct,
        'apply_tds': bool(data.get('apply_tds', True)),
    }
