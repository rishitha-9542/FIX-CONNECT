"""
FIXCONNECT - Parts Authenticity & Refrigerant Handling Validators
"""

ALLOWED_REFRIGERANTS = {'R32', 'R410A', 'R134A', 'R600A', 'R290'}
ALLOWED_RECALL_SEVERITIES = {'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'}


class PartsVaultError(Exception):
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class PartsVaultValidationError(PartsVaultError):
    status_code = 422


class PartsVaultNotFoundError(PartsVaultError):
    status_code = 404


def validate_seal_payload(data: dict) -> dict:
    sku = str(data.get('part_sku') or '').strip().upper()
    manufacturer = str(data.get('manufacturer') or '').strip()
    batch = str(data.get('batch_code') or '').strip().upper()
    serial = str(data.get('serial_number') or '').strip().upper()
    if len(sku) < 3 or len(manufacturer) < 2 or len(batch) < 3 or len(serial) < 4:
        raise PartsVaultValidationError("part_sku, manufacturer, batch_code, and serial_number are required")

    months = int(data.get('oem_warranty_months', 12))
    if months < 1 or months > 60:
        raise PartsVaultValidationError("oem_warranty_months must be between 1 and 60")
    return {
        'part_sku': sku[:64],
        'manufacturer': manufacturer[:80],
        'batch_code': batch[:40],
        'serial_number': serial[:64],
        'oem_warranty_months': months,
    }


def validate_refrigerant_payload(data: dict) -> dict:
    try:
        tech_id = int(data.get('technician_id'))
        issued = float(data.get('weight_issued_grams'))
        charged = float(data.get('weight_charged_grams'))
        recovered = float(data.get('weight_recovered_grams', 0.0))
    except (TypeError, ValueError) as exc:
        raise PartsVaultValidationError("technician_id and refrigerant weights must be numeric") from exc

    ref_type = str(data.get('refrigerant_type') or 'R32').strip().upper()
    if ref_type not in ALLOWED_REFRIGERANTS:
        raise PartsVaultValidationError(f"Unsupported refrigerant_type '{ref_type}'")

    if issued <= 0.0 or charged < 0.0 or recovered < 0.0:
        raise PartsVaultValidationError("Issued weight must be positive and charged/recovered weights non-negative")
    if charged + recovered > issued * 1.15:
        raise PartsVaultValidationError("Combined charged + recovered gas exceeds plausible cylinder mass")

    booking_id = str(data.get('booking_id') or '').strip()
    cyl_serial = str(data.get('cylinder_serial') or '').strip().upper()
    if len(booking_id) < 3 or len(cyl_serial) < 3:
        raise PartsVaultValidationError("booking_id and cylinder_serial are required")

    return {
        'technician_id': tech_id,
        'booking_id': booking_id[:32],
        'cylinder_serial': cyl_serial[:48],
        'refrigerant_type': ref_type,
        'weight_issued_grams': round(issued, 1),
        'weight_charged_grams': round(charged, 1),
        'weight_recovered_grams': round(recovered, 1),
    }
