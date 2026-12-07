"""
Unit tests for Vendor Portal Sync reconciliation & substitution engine (Domain 40).
"""

import pytest
from backend.domains.vendor_portal_sync.reconciliation_engine import (
    evaluate_three_way_match,
    is_substitution_acceptable,
)
from backend.domains.vendor_portal_sync.validators import VendorSyncError, validate_catalog_payload


def test_three_way_match_statuses():
    exact = evaluate_three_way_match(10000.0, 10000.0, 10003.0)
    assert exact['match_status'] == 'MATCHED'

    minor = evaluate_three_way_match(10000.0, 10000.0, 10150.0)
    assert minor['match_status'] == 'MINOR_VARIANCE'

    held = evaluate_three_way_match(10000.0, 9000.0, 10500.0)
    assert held['match_status'] == 'HOLD_FOR_REVIEW'


def test_substitution_price_guard_and_catalog_validation():
    assert is_substitution_acceptable(1000.0, 1120.0, 15.0) is True
    assert is_substitution_acceptable(1000.0, 1300.0, 15.0) is False

    with pytest.raises(VendorSyncError):
        validate_catalog_payload({'sku_code': 'X', 'vendor_name': '', 'part_name': ''})
