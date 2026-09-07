"""
FixConnect - Contractor & Technician Compliance Service Test Suite
Tests Verhoeff checksum algorithm, Aadhaar masking, AP GSTIN (Code 37) validation,
NCVT/SCVT trade certifications, police clearance, and workmen's compensation insurance.
"""

import pytest
from datetime import date, timedelta
from backend.services.contractor_compliance_service import (
    VerhoeffAlgorithm,
    ContractorComplianceService,
    compliance_service
)


class TestContractorComplianceService:

    @pytest.fixture
    def service(self):
        return ContractorComplianceService()

    def test_verhoeff_algorithm_validation(self):
        # Known valid Verhoeff numbers
        # Generate check digit for test base
        base = "23456789012"
        check_digit = VerhoeffAlgorithm.generate_check_digit(base)
        valid_num = base + check_digit
        assert VerhoeffAlgorithm.validate(valid_num) is True

        # Invalidate checksum
        invalid_num = base + ("0" if check_digit != "0" else "1")
        assert VerhoeffAlgorithm.validate(invalid_num) is False

        # Non-digits
        assert VerhoeffAlgorithm.validate("ABC123456789") is False
        assert VerhoeffAlgorithm.validate("") is False

    def test_mask_aadhaar_success(self, service):
        # Generate valid 12-digit number
        base = "98234412091"
        check = VerhoeffAlgorithm.generate_check_digit(base)
        valid_aadhaar = base + check

        res = service.mask_aadhaar(valid_aadhaar)
        assert res["valid"] is True
        assert res["masked"] == f"XXXX-XXXX-{valid_aadhaar[8:]}"
        assert res["last_four"] == valid_aadhaar[8:]
        assert res["error"] is None

    def test_mask_aadhaar_invalid_leading_digit(self, service):
        # Leading 0 or 1 is forbidden
        res = service.mask_aadhaar("082344120912")
        assert res["valid"] is False
        assert "cannot start with 0 or 1" in res["error"]

    def test_mask_aadhaar_invalid_length(self, service):
        res = service.mask_aadhaar("12345")
        assert res["valid"] is False
        assert "exactly 12 numeric digits" in res["error"]

    def test_validate_ap_gstin_valid(self, service):
        # Valid AP GSTIN starting with 37
        valid_gstin = "37AAAAA0000A1Z5"
        res = service.validate_ap_gstin(valid_gstin)
        assert res["valid"] is True
        assert res["state"] == "Andhra Pradesh"
        assert res["pan"] == "AAAAA0000A"

    def test_validate_ap_gstin_wrong_state(self, service):
        # State code 36 is Telangana, 29 is Karnataka
        res = service.validate_ap_gstin("36AAAAA0000A1Z5")
        assert res["valid"] is False
        assert "does not match Andhra Pradesh code '37'" in res["error"]

    def test_verify_iti_certificate_valid(self, service):
        res = service.verify_iti_certificate(
            cert_number="NCVT/AP/2018/88921",
            trade_code="RAC",
            issue_year=2018,
            institute_state="Andhra Pradesh"
        )
        assert res["verified"] is True
        assert res["trade_name"] == "Refrigeration and Air Conditioning Technician"
        assert res["category"] == "AC_FRIDGE"
        assert res["experience_years"] >= 5

    def test_verify_iti_certificate_unknown_trade(self, service):
        res = service.verify_iti_certificate(
            cert_number="NCVT/AP/2018/88921",
            trade_code="XYZ_UNKNOWN",
            issue_year=2018
        )
        assert res["verified"] is False
        assert "Unknown trade code" in res["error"]

    def test_evaluate_police_clearance_valid(self, service):
        today_str = str(date.today() - timedelta(days=60))
        res = service.evaluate_police_clearance(
            verification_number="AP-POL-VJA-2025-0912",
            issuing_station="Suryaraopet L&O PS",
            issue_date_str=today_str,
            has_adverse_record=False
        )
        assert res["cleared"] is True
        assert res["status"] == "VALID"
        assert res["days_remaining"] > 250

    def test_evaluate_police_clearance_expired(self, service):
        past_str = str(date.today() - timedelta(days=400))
        res = service.evaluate_police_clearance(
            verification_number="AP-POL-VJA-2023-0112",
            issuing_station="Governorpet PS",
            issue_date_str=past_str,
            has_adverse_record=False
        )
        assert res["cleared"] is False
        assert res["status"] == "EXPIRED"

    def test_evaluate_police_clearance_adverse_record(self, service):
        today_str = str(date.today())
        res = service.evaluate_police_clearance(
            verification_number="AP-POL-VJA-2026-BAD",
            issuing_station="One Town PS",
            issue_date_str=today_str,
            has_adverse_record=True
        )
        assert res["cleared"] is False
        assert res["status"] == "REJECTED_ADVERSE_RECORD"

    def test_validate_insurance_policy_valid(self, service):
        future_str = str(date.today() + timedelta(days=180))
        res = service.validate_insurance_policy(
            policy_number="OIC-WCI-882190",
            insurer_name="Oriental Insurance Co.",
            sum_assured=500000.0,
            expiry_date_str=future_str
        )
        assert res["valid"] is True
        assert res["is_active"] is True
        assert res["days_until_expiry"] > 100

    def test_validate_insurance_policy_low_sum_assured(self, service):
        future_str = str(date.today() + timedelta(days=180))
        res = service.validate_insurance_policy(
            policy_number="OIC-WCI-882190",
            insurer_name="Oriental Insurance Co.",
            sum_assured=200000.0,  # Below Rs. 5 Lakhs
            expiry_date_str=future_str
        )
        assert res["valid"] is False
        assert "below mandatory threshold" in res["error"]

    def test_composite_compliance_score(self, service):
        # Perfect compliance
        score_res = service.compute_composite_compliance_score(
            technician_id="TECH_101",
            aadhaar_status={"valid": True},
            police_status={"cleared": True},
            iti_status={"verified": True},
            insurance_status={"valid": True},
            safety_gear_attested=True
        )
        assert score_res["composite_score"] == 100
        assert score_res["certification_tier"] == "PLATINUM_CERTIFIED"
        assert score_res["eligible_for_dispatch"] is True
        assert score_res["eligible_for_high_voltage"] is True
