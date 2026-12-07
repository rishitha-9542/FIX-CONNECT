"""
Unit tests for Partner Onboarding readiness score & validators (Domain 42).
"""

import pytest
from backend.domains.partner_onboarding.onboarding_engine import compute_readiness_score
from backend.domains.partner_onboarding.validators import OnboardingError, validate_application


def test_readiness_scoring_weights():
    assert compute_readiness_score(
        verified_doc_types={'AADHAAR', 'PAN', 'BANK_CANCELLED_CHEQUE'},
        bgv_clear=True,
        experience_years=5,
        kit_dispatched=True,
    ) == 100.0

    partial = compute_readiness_score(
        verified_doc_types={'AADHAAR'},
        bgv_clear=False,
        experience_years=2,
        kit_dispatched=False,
    )
    assert partial == 19.0


def test_application_validation_rejects_short_phone():
    with pytest.raises(OnboardingError):
        validate_application({'applicant_name': 'Ravi', 'phone': '123', 'city_code': 'BLR', 'primary_trade': 'AC'})
