"""
FIXCONNECT - Digital Warranty Cards Validators
"""

INSPECTION_CAP_INR = 199.0
BOOKING_FEE_INR = 0.0


class DigitalWarrantyError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_issue_payload(serial_number, appliance_type, owner_user_id, coverage_months):
    sn = (serial_number or '').strip().upper()
    if len(sn) < 4:
        raise DigitalWarrantyError('Serial number must be at least 4 characters')
    appliance = (appliance_type or '').strip().upper()
    if not appliance:
        raise DigitalWarrantyError('Appliance type is required')
    if not owner_user_id or owner_user_id < 1:
        raise DigitalWarrantyError('Valid owner_user_id is required')
    if coverage_months < 3 or coverage_months > 60:
        raise DigitalWarrantyError('Coverage months must be between 3 and 60')
    return sn, appliance
