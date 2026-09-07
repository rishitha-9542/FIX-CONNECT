import pytest
from backend.services.technician_tax_withholding_service import (
    TechnicianTaxWithholdingService,
    ContractorEntityType,
    TDSCategory
)


@pytest.fixture
def tax_service():
    return TechnicianTaxWithholdingService()


def test_pan_and_tan_validation(tax_service):
    # Valid individual PAN
    valid_pan, msg = tax_service.validate_pan("ABCPS1234F")
    assert valid_pan is True

    # Invalid PAN (wrong format / length)
    invalid_pan, msg = tax_service.validate_pan("INVALIDPAN")
    assert invalid_pan is False

    # Valid TAN
    valid_tan, _ = tax_service.validate_tan("VJAF01928K")
    assert valid_tan is True


def test_tds_rate_determination_individual_above_threshold(tax_service):
    # Tech 102 has 125,000 cumulative (> 100,000)
    rate, cat, _ = tax_service.determine_tds_rate(technician_id=102, payout_amount=5000.0)
    assert rate == 1.0
    assert cat == TDSCategory.SECTION_194C_INDIVIDUAL


def test_tds_rate_determination_corporate(tax_service):
    # Tech 103 is a Company
    rate, cat, _ = tax_service.determine_tds_rate(technician_id=103, payout_amount=5000.0)
    assert rate == 2.0
    assert cat == TDSCategory.SECTION_194C_COMPANY


def test_tds_rate_determination_no_pan_penal(tax_service):
    # Register technician with invalid PAN
    tax_service.register_or_update_contractor(
        technician_id=999,
        full_name="Unverified Contractor",
        pan_number="BADPAN",
        entity_type=ContractorEntityType.INDIVIDUAL
    )
    rate, cat, _ = tax_service.determine_tds_rate(technician_id=999, payout_amount=40000.0)
    # Section 206AA penal rate 20%
    assert rate == 20.0
    assert cat == TDSCategory.SECTION_206AA_PENAL


def test_calculate_payout_withholding_and_ledger(tax_service):
    entry = tax_service.calculate_payout_withholding(
        technician_id=102,
        booking_id=5001,
        gross_amount=10000.0
    )
    assert entry.applicable_tds_rate_pct == 1.0
    assert entry.tds_amount_deducted == 100.0
    assert entry.net_payout_amount == 9900.0
    assert len(tax_service.withholding_ledger) == 1


def test_form_16a_generation(tax_service):
    # Perform withholding
    tax_service.calculate_payout_withholding(
        technician_id=102,
        booking_id=5002,
        gross_amount=15000.0
    )
    summary = tax_service.get_technician_tax_summary(102)
    assert summary["technician_id"] == 102
    assert summary["total_withholdings_count"] >= 1
