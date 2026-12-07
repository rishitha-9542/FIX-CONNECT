"""
Unit tests for Domain 34 OEM seal HMAC signatures, refrigerant mass balance, and validators.
"""

import pytest

from backend.domains.parts_warranty_vault.authenticity_engine import (
    compute_seal_signature,
    evaluate_refrigerant_mass_balance,
    verify_seal_signature,
)
from backend.domains.parts_warranty_vault.validators import PartsVaultValidationError, validate_refrigerant_payload


def test_oem_hmac_signature_and_tamper_detection():
    sig = compute_seal_signature('COMP-INVT-18K', 'BATCH-2026A', 'SN-990011')
    assert len(sig) == 64
    assert verify_seal_signature('COMP-INVT-18K', 'BATCH-2026A', 'SN-990011', sig) is True
    assert verify_seal_signature('COMP-INVT-18K', 'BATCH-2026A', 'SN-990011', 'tampered') is False


def test_refrigerant_mass_balance_compliance():
    ok = evaluate_refrigerant_mass_balance(800.0, 650.0, 120.0)
    assert ok['compliance_status'] == 'COMPLIANT'
    assert ok['unaccounted_loss_grams'] == 30.0

    bad = evaluate_refrigerant_mass_balance(800.0, 400.0, 50.0)
    assert bad['compliance_status'] == 'VIOLATION_FLAGGED'

    with pytest.raises(PartsVaultValidationError):
        validate_refrigerant_payload({
            'technician_id': 1,
            'booking_id': 'BK-1',
            'cylinder_serial': 'CYL-1',
            'refrigerant_type': 'UNKNOWN_GAS',
            'weight_issued_grams': 500,
            'weight_charged_grams': 400,
        })
