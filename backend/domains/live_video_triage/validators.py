"""
FIXCONNECT - Live Video Triage Validators
"""

ZERO_BOOKING_FEE_INR = 0.0
DOORSTEP_INSPECTION_CAP_INR = 199.0

VALID_APPLIANCES = {
    'AC',
    'REFRIGERATOR',
    'WASHING_MACHINE',
    'MICROWAVE',
    'RO_PURIFIER',
    'GEYSER',
    'DISHWASHER',
}

VALID_VERDICTS = {
    'DIY_SAFE_RESOLVED',
    'PARTS_PRE_STAGE_DISPATCH',
}


class VideoTriageError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_session_payload(customer_id, appliance_type, symptom_summary):
    if not customer_id or customer_id < 1:
        raise VideoTriageError('Valid customer_id is required')
    appliance = (appliance_type or '').strip().upper()
    if appliance not in VALID_APPLIANCES:
        raise VideoTriageError(f'Unsupported appliance type: {appliance}')
    symptom = (symptom_summary or '').strip()
    if len(symptom) < 5:
        raise VideoTriageError('Symptom summary must be at least 5 characters')
    return appliance, symptom


def validate_assessment_payload(probable_fault_code, verdict, prestage_sku='', prestage_qty=1, prestage_unit_inr=0.0):
    code = (probable_fault_code or '').strip().upper()
    if not code:
        raise VideoTriageError('Probable fault code is required')
    clean_verdict = (verdict or '').strip().upper()
    if clean_verdict not in VALID_VERDICTS:
        raise VideoTriageError(f'Invalid triage verdict: {clean_verdict}')
    sku = (prestage_sku or '').strip().upper()
    if clean_verdict == 'PARTS_PRE_STAGE_DISPATCH' and sku:
        if prestage_qty < 1 or prestage_unit_inr < 0:
            raise VideoTriageError('Pre-stage part quantity must be >= 1 and price >= 0')
    return code, clean_verdict, sku
