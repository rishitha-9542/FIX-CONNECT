"""
FIXCONNECT - Skill Certification Validators & Domain Exceptions
"""


ALLOWED_SAFETY_TIERS = {'LOW_VOLTAGE', 'HIGH_VOLTAGE', 'REFRIGERANT_PRESSURE', 'GAS_THERMAL'}


class SkillCertError(Exception):
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class CertValidationError(SkillCertError):
    status_code = 422


class CertNotFoundError(SkillCertError):
    status_code = 404


def validate_track_payload(data: dict) -> dict:
    cat = str(data.get('device_category') or '').strip().upper().replace(' ', '_')
    if len(cat) < 2:
        raise CertValidationError("device_category is required")
    tier = str(data.get('safety_tier') or 'HIGH_VOLTAGE').strip().upper()
    if tier not in ALLOWED_SAFETY_TIERS:
        raise CertValidationError(f"Unsupported safety_tier '{tier}'")
    validity = int(data.get('validity_months', 12))
    min_score = int(data.get('min_practical_score', 80))
    if not (3 <= validity <= 60) or not (50 <= min_score <= 100):
        raise CertValidationError("validity_months (3-60) or min_practical_score (50-100) out of bounds")
    return {
        'device_category': cat[:64],
        'safety_tier': tier,
        'validity_months': validity,
        'min_practical_score': min_score,
        'requires_mentor_signoff': bool(data.get('requires_mentor_signoff', True)),
    }


def validate_assessment_scores(safety: int, diagnostics: int, comms: int) -> tuple[int, int, int]:
    for name, val in [('safety_score', safety), ('diagnostics_score', diagnostics), ('customer_comms_score', comms)]:
        if val < 0 or val > 100:
            raise CertValidationError(f"{name} must be between 0 and 100")
    return safety, diagnostics, comms
