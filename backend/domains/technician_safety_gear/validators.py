"""
FIXCONNECT - Technician Safety Gear Validators
"""


class SafetyGearError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_kit_payload(payload: dict) -> dict:
    tech_id = int(payload.get('technician_id', 0))
    serial = str(payload.get('voltage_tester_serial', '')).upper().strip()
    expiry = str(payload.get('calibration_expiry', '')).strip()
    if tech_id <= 0 or len(serial) < 4 or len(expiry) != 10:
        raise SafetyGearError("Valid technician_id, voltage_tester_serial, and YYYY-MM-DD calibration_expiry required", 400)
    return {
        'technician_id': tech_id,
        'insulated_gloves_grade': str(payload.get('insulated_gloves_grade', 'CLASS_0_1000V')).upper()[:24],
        'voltage_tester_serial': serial[:48],
        'calibration_expiry': expiry,
    }
