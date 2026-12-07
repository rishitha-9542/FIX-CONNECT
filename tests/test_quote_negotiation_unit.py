"""
Unit tests for Quote Negotiation Pricing Engine & Validators:
- Multi-part bundle discount slabs & overrides
- OEM vs Certified Aftermarket vs Eco-Refurbished tier matrix pricing
- 18% GST & INR 0 booking / INR 199 inspection offset math
- Counter-offer discount floor/ceiling margin guardrails
- INR 199 doorstep inspection fee protection on defer/reject
- Deterministic SHA-256 lock hash generation
- Payload & expiry validation
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import pytest

from backend.domains.quote_negotiation import quote_pricing_engine as engine
from backend.domains.quote_negotiation.validators import (
    QuoteConflictError,
    QuoteGuardrailError,
    QuoteValidationError,
    validate_bundle_expiry,
    validate_create_bundle_payload,
    validate_defer_payload,
    validate_gst_bounds,
    validate_inspection_fee_protection,
    validate_tier_comparison_tiers,
)


def test_multi_part_bundle_discount_slabs_and_override():
    one = engine.calculate_multi_part_bundle_discount(1, Decimal('2000.00'))
    assert one['bundle_discount_pct'] == Decimal('0.00')
    assert one['bundle_discount_inr'] == Decimal('0.00')
    assert one['net_parts_cost_inr'] == Decimal('2000.00')

    two = engine.calculate_multi_part_bundle_discount(2, Decimal('2000.00'))
    assert two['bundle_discount_pct'] == Decimal('5.00')
    assert two['bundle_discount_inr'] == Decimal('100.00')
    assert two['net_parts_cost_inr'] == Decimal('1900.00')

    four = engine.calculate_multi_part_bundle_discount(4, Decimal('2000.00'))
    assert four['bundle_discount_pct'] == Decimal('12.00')
    assert four['bundle_discount_inr'] == Decimal('240.00')
    assert four['net_parts_cost_inr'] == Decimal('1760.00')

    ov = engine.calculate_multi_part_bundle_discount(1, Decimal('2000.00'), override_pct=Decimal('15.00'))
    assert ov['bundle_discount_inr'] == Decimal('300.00')
    assert ov['net_parts_cost_inr'] == Decimal('1700.00')

    with pytest.raises(ValueError):
        engine.calculate_multi_part_bundle_discount(1, Decimal('1000.00'), override_pct=Decimal('25.00'))


def test_tier_pricing_18_pct_gst_and_zero_booking_and_199_offset():
    res = engine.compute_tier_pricing(
        tier_code='OEM',
        base_parts_cost_inr=Decimal('2000.00'),
        labor_cost_inr=Decimal('500.00'),
        parts_count=2,  # 5% bundle discount -> net parts = 1900.00
    )
    assert res['booking_fee_inr'] == Decimal('0.00')
    assert res['inspection_fee_inr'] == Decimal('199.00')
    assert res['net_parts_cost_inr'] == Decimal('1900.00')
    assert res['taxable_subtotal_inr'] == Decimal('2400.00')
    assert res['gst_rate_pct'] == Decimal('18.00')
    assert res['gst_amount_inr'] == Decimal('432.00')
    assert res['gross_repair_total_inr'] == Decimal('2832.00')
    assert res['inspection_offset_inr'] == Decimal('199.00')
    assert res['net_payable_inr'] == Decimal('2633.00')
    assert res['margin_inr'] > Decimal('0.00')


def test_generate_three_tier_matrix_and_comparison_deltas():
    matrix = engine.generate_multi_tier_matrix(
        oem_base_parts_cost_inr=Decimal('4000.00'),
        labor_cost_inr=Decimal('600.00'),
        parts_count=3,
    )
    assert [t['tier_code'] for t in matrix] == ['OEM', 'CERTIFIED_AFTERMARKET', 'ECO_REFURBISHED']
    assert matrix[0]['net_payable_inr'] > matrix[1]['net_payable_inr'] > matrix[2]['net_payable_inr']
    assert matrix[0]['warranty_days'] == 180
    assert matrix[1]['warranty_days'] == 90
    assert matrix[2]['warranty_days'] == 30

    comp = engine.build_tier_comparison_summary(matrix)
    assert comp['tier_count'] == 3
    assert comp['booking_fee_inr'] == 0.0
    assert comp['gst_rate_pct'] == 18.0
    assert comp['inspection_fee_protected_inr'] == 199.0
    assert comp['comparisons'][0]['savings_vs_oem_inr'] == 0.0
    assert comp['comparisons'][1]['savings_vs_oem_inr'] > 0.0
    assert comp['comparisons'][2]['savings_vs_oem_inr'] > comp['comparisons'][1]['savings_vs_oem_inr']


def test_counter_offer_feasibility_and_margin_floor_guardrails():
    # OEM pre_counter_subtotal = 3000, COGS = 1800 (40% initial margin)
    ok = engine.analyze_counter_offer_feasibility(
        tier_code='OEM',
        pre_counter_subtotal_inr=Decimal('3000.00'),
        wholesale_cogs_inr=Decimal('1800.00'),
        requested_discount_pct=Decimal('10.00'),
    )
    assert ok['is_feasible'] is True
    assert ok['proposed_subtotal_inr'] == Decimal('2700.00')
    assert ok['proposed_gst_inr'] == Decimal('486.00')
    assert ok['proposed_net_payable_inr'] == Decimal('2987.00')
    assert ok['feasibility_grade'] == 'AUTO_RECOMMENDED'

    # 20% off OEM exceeds OEM max_counter_discount_pct (15%) -> BELOW_MARGIN_FLOOR
    bad_ceiling = engine.analyze_counter_offer_feasibility(
        tier_code='OEM',
        pre_counter_subtotal_inr=Decimal('3000.00'),
        wholesale_cogs_inr=Decimal('1800.00'),
        requested_discount_pct=Decimal('20.00'),
    )
    assert bad_ceiling['is_feasible'] is False
    assert bad_ceiling['feasibility_grade'] == 'BELOW_MARGIN_FLOOR'

    # Even within 15% ceiling, if COGS is high and margin drops below 10% hard floor -> blocked
    bad_floor = engine.analyze_counter_offer_feasibility(
        tier_code='OEM',
        pre_counter_subtotal_inr=Decimal('3000.00'),
        wholesale_cogs_inr=Decimal('2550.00'),
        requested_discount_pct=Decimal('10.00'),  # 2700 subtotal -> 150 margin (5.56% < 10%)
    )
    assert bad_floor['is_feasible'] is False
    assert bad_floor['feasibility_grade'] == 'BELOW_MARGIN_FLOOR'


def test_inspection_fee_199_protection_and_gst_bounds_and_expiry():
    defer_math = engine.compute_inspection_only_deferral()
    assert defer_math['booking_fee_inr'] == Decimal('0.00')
    assert defer_math['final_payable_inr'] == Decimal('199.00')
    assert defer_math['gst_amount_inr'] == Decimal('0.00')

    assert validate_inspection_fee_protection(199.00, False) == Decimal('199.00')
    with pytest.raises(QuoteGuardrailError):
        validate_inspection_fee_protection(199.00, waive_inspection_fee=True)
    with pytest.raises(QuoteGuardrailError):
        validate_inspection_fee_protection(Decimal('99.00'), False)

    defer_valid = validate_defer_payload({'decision': 'DEFER', 'inspection_fee_inr': '199.00'})
    assert defer_valid['protected_inspection_fee_inr'] == Decimal('199.00')

    validate_gst_bounds(Decimal('18.00'), Decimal('1000.00'), Decimal('180.00'))
    with pytest.raises(QuoteValidationError):
        validate_gst_bounds(Decimal('12.00'), Decimal('1000.00'), Decimal('120.00'))
    with pytest.raises(QuoteValidationError):
        validate_gst_bounds(Decimal('18.00'), Decimal('1000.00'), Decimal('150.00'))

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    validate_bundle_expiry(now + timedelta(hours=2), now=now)
    with pytest.raises(QuoteConflictError):
        validate_bundle_expiry(now - timedelta(minutes=1), now=now)


def test_payload_and_tier_comparison_validators_and_lock_hash():
    with pytest.raises(QuoteValidationError):
        validate_create_bundle_payload({
            'booking_id': 'BK-1',
            'diagnosis_summary': 'Compressor fault detected',
            'oem_base_parts_cost_inr': 2000,
            'booking_fee_inr': 49,  # must be 0.00
        })

    with pytest.raises(QuoteValidationError):
        validate_tier_comparison_tiers([{'tier_code': 'OEM'}])

    h1 = engine.generate_quote_lock_hash(
        'QBND-1', 2, 'TIER_LOCKED', 'CERTIFIED_AFTERMARKET',
        Decimal('2000.00'), Decimal('360.00'), Decimal('2161.00'), '2026-12-07T05:00:00'
    )
    h2 = engine.generate_quote_lock_hash(
        'QBND-1', 2, 'TIER_LOCKED', 'CERTIFIED_AFTERMARKET',
        Decimal('2000.00'), Decimal('360.00'), Decimal('2161.00'), '2026-12-07T05:00:00'
    )
    h3 = engine.generate_quote_lock_hash(
        'QBND-1', 2, 'TIER_LOCKED', 'OEM',
        Decimal('2000.00'), Decimal('360.00'), Decimal('2161.00'), '2026-12-07T05:00:00'
    )
    assert len(h1) == 64
    assert h1 == h2
    assert h1 != h3
