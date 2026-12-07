"""
Unit tests for Domain 33 GST Compliance splitter, IRN generator, ITC offset, and GSTIN validator.
"""

import pytest

from backend.domains.gst_compliance.gst_filing_engine import (
    compute_net_tax_liability,
    generate_irn_and_qr,
    split_gst_components,
)
from backend.domains.gst_compliance.validators import GstValidationError, validate_gstin


def test_intra_vs_inter_state_gst_splitting():
    intra = split_gst_components(2000.0, 18.0, '37', '37')
    assert intra['is_inter_state'] is False
    assert intra['cgst_inr'] == 180.0
    assert intra['sgst_inr'] == 180.0
    assert intra['igst_inr'] == 0.0
    assert intra['total_invoice_inr'] == 2360.0

    inter = split_gst_components(2000.0, 18.0, '37', '29')
    assert inter['is_inter_state'] is True
    assert inter['cgst_inr'] == 0.0
    assert inter['igst_inr'] == 360.0


def test_irn_hash_and_itc_net_liability():
    irn1, qr = generate_irn_and_qr('INV-100', '2026-12', '998717', 2360.0, None)
    assert len(irn1) == 64
    assert '998717' in qr

    net = compute_net_tax_liability(180.0, 180.0, 0.0, 120.0)
    assert net['gross_output_tax_inr'] == 360.0
    assert net['itc_utilized_inr'] == 120.0
    assert net['net_cash_payable_inr'] == 240.0


def test_gstin_validation():
    assert validate_gstin('37aabcf9123k1z5') == '37AABCF9123K1Z5'
    with pytest.raises(GstValidationError):
        validate_gstin('INVALID123')
