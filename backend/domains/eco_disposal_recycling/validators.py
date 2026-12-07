"""
FIXCONNECT - Eco Disposal & Recycling Validators
"""

GREEN_RATE_PER_KG_INR = 15.0


class EcoDisposalError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_pickup_payload(customer_id, appliance_category, estimated_weight_kg):
    category = (appliance_category or '').strip().upper()
    if not customer_id or customer_id < 1 or not category:
        raise EcoDisposalError('Customer ID and appliance category are required')
    if estimated_weight_kg <= 0 or estimated_weight_kg > 500:
        raise EcoDisposalError('Estimated weight must be between 0.1 and 500 kg')
    return category


def compute_green_credits(weight_kg):
    if weight_kg <= 0:
        raise EcoDisposalError('Actual weight must be positive')
    return round(weight_kg * GREEN_RATE_PER_KG_INR, 2)
