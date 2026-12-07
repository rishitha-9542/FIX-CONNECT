"""
Unit tests for Domain 37 skill certification scoring, expiry evaluation, and validators.
"""

from datetime import date, timedelta
import pytest

from backend.domains.skill_certification.certification_engine import (
    compute_composite_assessment,
    evaluate_license_status,
)
from backend.domains.skill_certification.validators import CertValidationError, validate_track_payload


def test_assessment_composite_and_license_expiry():
    score, passed = compute_composite_assessment(90, 85, 80, min_pass=80)
    assert score == 86.2 and passed is True

    _, failed = compute_composite_assessment(60, 95, 95, min_pass=80)
    assert failed is False  # Safety score < 75 fails safety gate

    assert evaluate_license_status((date.today() + timedelta(days=90)).isoformat(), 'ACTIVE') == 'ACTIVE'
    assert evaluate_license_status((date.today() + timedelta(days=10)).isoformat(), 'ACTIVE') == 'EXPIRING_SOON'
    assert evaluate_license_status((date.today() - timedelta(days=1)).isoformat(), 'ACTIVE') == 'EXPIRED'


def test_track_validation():
    with pytest.raises(CertValidationError):
        validate_track_payload({'device_category': 'AC', 'safety_tier': 'INVALID'})
