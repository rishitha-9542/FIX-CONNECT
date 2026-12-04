"""
Unit tests for RFQ Weighted Quote Scoring, Landed Cost GST & Contract Variance Engine.
"""

from decimal import Decimal
import pytest

from backend.domains.procurement_rfq.bidding_engine import (
    compute_landed_total,
    evaluate_contract_variance,
    score_rfq_bids,
)
from backend.domains.procurement_rfq.validators import ProcurementRFQError, validate_bid_payload, validate_rfq_payload


def test_landed_gst_weighted_bid_scoring_and_contract_variance():
    landed = compute_landed_total(Decimal("5000.00"), 10, Decimal("18.00"))
    assert landed == Decimal("59000.00")

    bids = [
        {"id": 1, "quoted_unit_price": Decimal("5000.00"), "lead_time_days": 7, "oem_tier": "TIER_2_AFTERMARKET", "warranty_months": 6},
        {"id": 2, "quoted_unit_price": Decimal("5200.00"), "lead_time_days": 2, "oem_tier": "TIER_1_OEM", "warranty_months": 12},
    ]
    ranked = score_rfq_bids(bids, price_weight_pct=50, lead_time_weight_pct=25, quality_weight_pct=25)
    assert ranked[0]["id"] == 2  # Fast OEM tier beats slight discount slow aftermarket
    assert ranked[0]["weighted_score"] > ranked[1]["weighted_score"]

    var = evaluate_contract_variance(Decimal("5500.00"), Decimal("5000.00"))
    assert var["exceeds_contract"] is True
    assert var["variance_pct"] == 10.0


def test_rfq_and_bid_payload_validation():
    with pytest.raises(ProcurementRFQError):
        validate_rfq_payload(
            {
                "title": "Compressors",
                "sku": "CMP-1",
                "part_description": "Inverter compressor",
                "quantity_requested": 10,
                "target_unit_price": 4000,
                "bidding_deadline": "2026-12-20",
                "price_weight_pct": 80,
                "lead_time_weight_pct": 30,
                "quality_weight_pct": 10,
            }
        )
    with pytest.raises(ProcurementRFQError):
        validate_bid_payload(
            {
                "vendor_name": "Bad GSTIN Supplier",
                "vendor_gstin": "INVALID123",
                "quoted_unit_price": 4500,
                "lead_time_days": 3,
            }
        )
