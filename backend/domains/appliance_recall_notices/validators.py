"""
FIXCONNECT - Appliance Recall Notices Validators
"""


class RecallNoticeError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_bulletin_payload(payload: dict) -> dict:
    mfg = str(payload.get('manufacturer', '')).strip()
    cat = str(payload.get('device_category', '')).upper().strip()
    pat = str(payload.get('model_pattern', '')).upper().strip()
    sprefix = str(payload.get('serial_prefix', '')).upper().strip()
    hazard = str(payload.get('defect_hazard', '')).strip()
    if not mfg or not cat or not pat or len(sprefix) < 2 or len(hazard) < 5:
        raise RecallNoticeError("manufacturer, device_category, model_pattern, serial_prefix, and defect_hazard required", 400)
    return {
        'bulletin_code': str(payload.get('bulletin_code', '')).upper().strip(),
        'manufacturer': mfg[:64],
        'device_category': cat[:48],
        'model_pattern': pat[:64],
        'serial_prefix': sprefix[:24],
        'defect_hazard': hazard[:160],
        'zero_fee_remedy': True,
        'is_active': True,
    }
