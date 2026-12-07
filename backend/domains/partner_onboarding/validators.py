"""
FIXCONNECT - Partner Onboarding Validators
"""

VALID_DOC_TYPES = {'AADHAAR', 'PAN', 'BANK_CANCELLED_CHEQUE', 'TRADE_CERT'}
VALID_SIZES = {'S', 'M', 'L', 'XL', 'XXL'}


class OnboardingError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_application(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise OnboardingError("JSON body required", 400)
    name = str(payload.get('applicant_name', '')).strip()
    phone = str(payload.get('phone', '')).strip()
    city = str(payload.get('city_code', '')).upper().strip()
    trade = str(payload.get('primary_trade', '')).upper().strip()
    if len(name) < 2 or len(phone) < 10 or not city or not trade:
        raise OnboardingError("applicant_name, phone (>=10 chars), city_code, and primary_trade are required", 400)
    try:
        exp = int(payload.get('experience_years', 1))
    except (TypeError, ValueError) as exc:
        raise OnboardingError("experience_years must be an integer", 400) from exc
    if exp < 0 or exp > 50:
        raise OnboardingError("experience_years must be between 0 and 50", 422)
    return {
        'applicant_name': name[:100],
        'phone': phone[:20],
        'city_code': city[:24],
        'primary_trade': trade[:48],
        'experience_years': exp,
    }


def validate_kyc_doc(payload: dict) -> dict:
    doc_type = str(payload.get('doc_type', '')).upper().strip()
    masked = str(payload.get('masked_number', '')).strip()
    if doc_type not in VALID_DOC_TYPES:
        raise OnboardingError(f"Unsupported doc_type '{doc_type}'", 400)
    if len(masked) < 4:
        raise OnboardingError("masked_number must be at least 4 characters", 400)
    return {'doc_type': doc_type, 'masked_number': masked[:48]}
