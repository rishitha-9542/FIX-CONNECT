"""
Unit tests for GS1 Barcode Delegation, Custody State Transitions & Warranty Expiry Engine.
"""

from datetime import date, timedelta
import pytest

from backend.domains.parts_serialization.traceability_engine import (
    can_transition_unit,
    compute_warranty_expiry,
    mint_gs1_serial_identity,
    verify_barcode_authenticity,
)
from backend.domains.parts_serialization.validators import (
    PartsSerializationError,
    validate_mint_batch_payload,
    validate_quarantine_payload,
)


def test_gs1_mint_and_verify_delegate_to_barcoding_service():
    gs1 = mint_gs1_serial_identity("COMP-INV-15T", "BATCH2026", sequence=42, year=2026)
    assert gs1["serial_number"] == "SN2026000042"
    assert gs1["gtin_14"].startswith("0890")
    assert gs1["code128_checksum"] >= 0

    verified = verify_barcode_authenticity(gs1["composite_barcode_text"], "COMP-INV-15T")
    assert verified["valid"] is True
    assert verified["status"] == "VERIFIED_AUTHENTIC_OEM"

    mismatch = verify_barcode_authenticity(gs1["composite_barcode_text"], "WATER-VALVE-99")
    assert mismatch["valid"] is False
    assert mismatch["status"] == "SKU_MISMATCH_SUSPECT"


def test_custody_transitions_warranty_and_validation():
    assert can_transition_unit("IN_DEPOT", "IN_VAN_STOCK") is True
    assert can_transition_unit("IN_DEPOT", "CONSUMED_ON_JOB") is False
    assert can_transition_unit("IN_VAN_STOCK", "CONSUMED_ON_JOB") is True
    assert can_transition_unit("RETURNED_TO_VENDOR", "IN_DEPOT") is False

    install_day = date(2026, 12, 1)
    assert compute_warranty_expiry(install_day, 6) == install_day + timedelta(days=180)

    with pytest.raises(PartsSerializationError):
        validate_mint_batch_payload({"sku": "AC", "part_name": "Part", "batch_number": "B1", "quantity": 100})
    with pytest.raises(PartsSerializationError):
        validate_quarantine_payload({"defect_category": "BAD_CAT", "severity": "MEDIUM"})
