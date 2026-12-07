"""
Unit tests for Domain 36 multi-party escrow waterfall, UTR digest, and validators.
"""

import pytest

from backend.domains.escrow_settlements.settlement_engine import (
    compute_settlement_waterfall,
    generate_batch_utr_digest,
)
from backend.domains.escrow_settlements.validators import SettlementValidationError, validate_split_payload


def test_settlement_waterfall_splits_cleanly():
    res = compute_settlement_waterfall(2360.0, parts_supplier_split_inr=400.0, platform_commission_pct=10.0, holdback_pct=5.0)
    assert res['base_taxable_inr'] == 2000.0
    assert res['gst_bucket_inr'] == 360.0
    assert res['platform_commission_inr'] == 200.0
    assert res['tds_withheld_inr'] == 14.0
    assert res['holdback_reserve_inr'] == 70.0
    assert res['technician_net_payout_inr'] == 1316.0

    utr = generate_batch_utr_digest('SETL-1', ['SPL-A', 'SPL-B'], 2632.0)
    assert len(utr) == 64


def test_split_validators_reject_excessive_parts_split():
    with pytest.raises(SettlementValidationError):
        validate_split_payload({
            'booking_id': 'BK-10',
            'technician_id': 1,
            'gross_collected_inr': 1000.0,
            'parts_supplier_split_inr': 900.0,
        })
