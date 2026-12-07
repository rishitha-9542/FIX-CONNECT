"""
FIXCONNECT - Pure Decimal Quote Pricing, Multi-Part Bundle Discount, Margin Feasibility & GST Engine
Handles:
- OEM vs Certified Aftermarket vs Eco-Refurbished tier pricing profiles
- Multi-part bundle discount math
- Counter-offer margin feasibility guardrails
- 18% GST + INR 0.00 booking fee + INR 199.00 doorstep inspection offset / protection math
- Deterministic SHA-256 quote lock hash generation
"""

from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from typing import Iterable

ZERO = Decimal('0.00')
TWO = Decimal('0.01')
HUNDRED = Decimal('100.00')

BOOKING_FEE_INR = Decimal('0.00')
INSPECTION_FEE_INR = Decimal('199.00')
GST_RATE_PCT = Decimal('18.00')

MAX_BUNDLE_DISCOUNT_PCT = Decimal('20.00')
HARD_FLOOR_MARGIN_PCT = Decimal('10.00')
MAX_COUNTER_DISCOUNT_CEILING_PCT = Decimal('25.00')

TIER_PROFILES = {
    'OEM': {
        'tier_label': 'Genuine OEM',
        'parts_multiplier': Decimal('1.00'),
        'cogs_ratio': Decimal('0.62'),
        'default_warranty_days': 180,
        'default_turnaround_hours': 24,
        'target_min_margin_pct': Decimal('18.00'),
        'max_counter_discount_pct': Decimal('15.00'),
    },
    'CERTIFIED_AFTERMARKET': {
        'tier_label': 'Certified Aftermarket',
        'parts_multiplier': Decimal('0.75'),
        'cogs_ratio': Decimal('0.56'),
        'default_warranty_days': 90,
        'default_turnaround_hours': 18,
        'target_min_margin_pct': Decimal('15.00'),
        'max_counter_discount_pct': Decimal('20.00'),
    },
    'ECO_REFURBISHED': {
        'tier_label': 'Eco-Refurbished',
        'parts_multiplier': Decimal('0.55'),
        'cogs_ratio': Decimal('0.48'),
        'default_warranty_days': 30,
        'default_turnaround_hours': 12,
        'target_min_margin_pct': Decimal('12.00'),
        'max_counter_discount_pct': Decimal('25.00'),
    },
}


def q2(value: Decimal | int | float | str) -> Decimal:
    return Decimal(str(value)).quantize(TWO, rounding=ROUND_HALF_UP)


def calculate_multi_part_bundle_discount(
    parts_count: int,
    base_parts_cost_inr: Decimal,
    override_pct: Decimal | None = None,
) -> dict:
    """
    Computes multi-part bundle discount:
    - 1 part: 0.00%
    - 2 parts: 5.00%
    - 3 parts: 8.00%
    - 4+ parts: 12.00%
    Explicit override_pct (0%..20%) supersedes the default slab when provided.
    """
    count = int(parts_count)
    if count < 1:
        raise ValueError("parts_count must be >= 1")
    base = q2(base_parts_cost_inr)
    if base < ZERO:
        raise ValueError("base_parts_cost_inr must be >= 0")

    if override_pct is not None:
        pct = q2(override_pct)
        if pct < ZERO or pct > MAX_BUNDLE_DISCOUNT_PCT:
            raise ValueError(f"bundle_discount_pct must be between 0.00 and {MAX_BUNDLE_DISCOUNT_PCT}")
    else:
        if count == 1:
            pct = ZERO
        elif count == 2:
            pct = Decimal('5.00')
        elif count == 3:
            pct = Decimal('8.00')
        else:
            pct = Decimal('12.00')

    discount_inr = q2(base * pct / HUNDRED)
    net_parts_inr = q2(max(ZERO, base - discount_inr))
    return {
        'parts_count': count,
        'bundle_discount_pct': pct,
        'bundle_discount_inr': discount_inr,
        'net_parts_cost_inr': net_parts_inr,
    }


def compute_tier_pricing(
    tier_code: str,
    base_parts_cost_inr: Decimal,
    labor_cost_inr: Decimal,
    parts_count: int = 1,
    bundle_discount_pct_override: Decimal | None = None,
    counter_discount_inr: Decimal = ZERO,
    wholesale_cogs_inr: Decimal | None = None,
    apply_inspection_offset: bool = True,
) -> dict:
    """
    Computes full Decimal pricing breakdown for a single quote option tier:
    - Multi-part bundle discount on base_parts_cost_inr
    - Counter-offer discount deduction
    - 18% GST on taxable_subtotal_inr
    - INR 0.00 booking fee & INR 199.00 inspection offset math
    - Gross margin INR and margin %
    """
    code = str(tier_code).strip().upper()
    if code not in TIER_PROFILES:
        raise ValueError(f"Unsupported tier_code '{tier_code}'")

    profile = TIER_PROFILES[code]
    base_parts = q2(base_parts_cost_inr)
    labor = q2(labor_cost_inr)
    counter_disc = q2(counter_discount_inr)

    if base_parts < ZERO or labor < ZERO or counter_disc < ZERO:
        raise ValueError("Monetary inputs must be non-negative.")

    bundle_info = calculate_multi_part_bundle_discount(
        parts_count=parts_count,
        base_parts_cost_inr=base_parts,
        override_pct=bundle_discount_pct_override,
    )
    net_parts = bundle_info['net_parts_cost_inr']
    pre_counter_subtotal = q2(net_parts + labor)
    if counter_disc > pre_counter_subtotal:
        raise ValueError("counter_discount_inr cannot exceed pre-discount subtotal.")

    taxable_subtotal = q2(pre_counter_subtotal - counter_disc)
    gst_amount = q2(taxable_subtotal * GST_RATE_PCT / HUNDRED)
    gross_repair_total = q2(taxable_subtotal + gst_amount)

    if apply_inspection_offset:
        inspection_offset = q2(min(INSPECTION_FEE_INR, gross_repair_total))
    else:
        inspection_offset = ZERO

    net_payable = q2(max(ZERO, gross_repair_total - inspection_offset))

    if wholesale_cogs_inr is None:
        cogs = q2((base_parts * profile['cogs_ratio']) + (labor * Decimal('0.45')))
    else:
        cogs = q2(wholesale_cogs_inr)

    margin_inr = q2(taxable_subtotal - cogs)
    margin_pct = float(q2((margin_inr / taxable_subtotal) * HUNDRED)) if taxable_subtotal > ZERO else 0.0

    return {
        'tier_code': code,
        'tier_label': profile['tier_label'],
        'parts_count': bundle_info['parts_count'],
        'base_parts_cost_inr': base_parts,
        'bundle_discount_pct': bundle_info['bundle_discount_pct'],
        'bundle_discount_inr': bundle_info['bundle_discount_inr'],
        'net_parts_cost_inr': net_parts,
        'labor_cost_inr': labor,
        'pre_counter_subtotal_inr': pre_counter_subtotal,
        'counter_discount_inr': counter_disc,
        'taxable_subtotal_inr': taxable_subtotal,
        'gst_rate_pct': GST_RATE_PCT,
        'gst_amount_inr': gst_amount,
        'gross_repair_total_inr': gross_repair_total,
        'booking_fee_inr': BOOKING_FEE_INR,
        'inspection_fee_inr': INSPECTION_FEE_INR,
        'inspection_offset_inr': inspection_offset,
        'net_payable_inr': net_payable,
        'wholesale_cogs_inr': cogs,
        'margin_inr': margin_inr,
        'margin_pct': margin_pct,
    }


def generate_multi_tier_matrix(
    oem_base_parts_cost_inr: Decimal,
    labor_cost_inr: Decimal,
    parts_count: int = 1,
    oem_wholesale_cogs_inr: Decimal | None = None,
    tier_overrides: dict | None = None,
) -> list[dict]:
    """
    Generates a side-by-side 3-tier matrix (OEM, CERTIFIED_AFTERMARKET, ECO_REFURBISHED)
    with consistent bundle discounts, 18% GST, INR 0 booking, and INR 199 inspection offset.
    """
    overrides = tier_overrides or {}
    oem_parts = q2(oem_base_parts_cost_inr)
    labor = q2(labor_cost_inr)
    matrix = []

    for code in ('OEM', 'CERTIFIED_AFTERMARKET', 'ECO_REFURBISHED'):
        profile = TIER_PROFILES[code]
        ov = overrides.get(code, {})
        parts_cost = q2(ov['base_parts_cost_inr']) if 'base_parts_cost_inr' in ov else q2(
            oem_parts * profile['parts_multiplier']
        )
        tier_labor = q2(ov['labor_cost_inr']) if 'labor_cost_inr' in ov else labor
        cogs_override = ov.get('wholesale_cogs_inr')
        if cogs_override is None and code == 'OEM' and oem_wholesale_cogs_inr is not None:
            cogs_override = q2(oem_wholesale_cogs_inr)

        computed = compute_tier_pricing(
            tier_code=code,
            base_parts_cost_inr=parts_cost,
            labor_cost_inr=tier_labor,
            parts_count=parts_count,
            bundle_discount_pct_override=ov.get('bundle_discount_pct'),
            counter_discount_inr=Decimal(str(ov.get('counter_discount_inr', '0.00'))),
            wholesale_cogs_inr=q2(cogs_override) if cogs_override is not None else None,
            apply_inspection_offset=True,
        )
        computed['warranty_days'] = int(ov.get('warranty_days', profile['default_warranty_days']))
        computed['estimated_turnaround_hours'] = int(
            ov.get('estimated_turnaround_hours', profile['default_turnaround_hours'])
        )
        computed['is_recommended'] = bool(
            ov.get('is_recommended', code == 'CERTIFIED_AFTERMARKET')
        )
        computed['parts_description'] = str(
            ov.get('parts_description')
            or f"{profile['tier_label']} replacement assembly ({parts_count} part{'s' if parts_count > 1 else ''})"
        )
        matrix.append(computed)

    return matrix


def analyze_counter_offer_feasibility(
    tier_code: str,
    pre_counter_subtotal_inr: Decimal,
    wholesale_cogs_inr: Decimal,
    proposed_subtotal_inr: Decimal | None = None,
    requested_discount_pct: Decimal | None = None,
    apply_inspection_offset: bool = True,
) -> dict:
    """
    Evaluates a customer or technician counter-offer against discount ceilings,
    hard margin floor (10%), and tier target margin thresholds, and returns exact
    18% GST + INR 199 inspection offset math.
    """
    code = str(tier_code).strip().upper()
    if code not in TIER_PROFILES:
        raise ValueError(f"Unsupported tier_code '{tier_code}'")

    profile = TIER_PROFILES[code]
    orig_sub = q2(pre_counter_subtotal_inr)
    cogs = q2(wholesale_cogs_inr)

    if orig_sub <= ZERO:
        raise ValueError("pre_counter_subtotal_inr must be > 0")

    if proposed_subtotal_inr is not None:
        prop_sub = q2(proposed_subtotal_inr)
        if prop_sub <= ZERO:
            raise ValueError("proposed_subtotal_inr must be > 0")
        if prop_sub > orig_sub:
            raise ValueError("proposed_subtotal_inr cannot exceed original subtotal.")
        disc_inr = q2(orig_sub - prop_sub)
        disc_pct = q2((disc_inr / orig_sub) * HUNDRED)
    elif requested_discount_pct is not None:
        disc_pct = q2(requested_discount_pct)
        if disc_pct < ZERO or disc_pct > Decimal('100.00'):
            raise ValueError("requested_discount_pct must be between 0.00 and 100.00")
        disc_inr = q2(orig_sub * disc_pct / HUNDRED)
        prop_sub = q2(orig_sub - disc_inr)
    else:
        raise ValueError("Either proposed_subtotal_inr or requested_discount_pct is required.")

    gst_inr = q2(prop_sub * GST_RATE_PCT / HUNDRED)
    gross_total = q2(prop_sub + gst_inr)
    inspection_offset = q2(min(INSPECTION_FEE_INR, gross_total)) if apply_inspection_offset else ZERO
    net_payable = q2(max(ZERO, gross_total - inspection_offset))

    margin_inr = q2(prop_sub - cogs)
    margin_pct_dec = q2((margin_inr / prop_sub) * HUNDRED) if prop_sub > ZERO else ZERO
    margin_pct = float(margin_pct_dec)

    tier_max_disc = profile['max_counter_discount_pct']
    tier_target_margin = profile['target_min_margin_pct']

    violates_ceiling = disc_pct > MAX_COUNTER_DISCOUNT_CEILING_PCT or disc_pct > tier_max_disc
    violates_margin_floor = prop_sub < cogs or margin_pct_dec < HARD_FLOOR_MARGIN_PCT

    if violates_ceiling or violates_margin_floor:
        feasibility_grade = 'BELOW_MARGIN_FLOOR'
        is_feasible = False
    elif margin_pct_dec >= tier_target_margin:
        feasibility_grade = 'AUTO_RECOMMENDED'
        is_feasible = True
    else:
        feasibility_grade = 'REQUIRES_TECH_REVIEW'
        is_feasible = True

    return {
        'tier_code': code,
        'original_subtotal_inr': orig_sub,
        'proposed_subtotal_inr': prop_sub,
        'discount_inr': disc_inr,
        'requested_discount_pct': disc_pct,
        'proposed_gst_inr': gst_inr,
        'proposed_gross_total_inr': gross_total,
        'inspection_offset_inr': inspection_offset,
        'proposed_net_payable_inr': net_payable,
        'projected_margin_inr': margin_inr,
        'projected_margin_pct': margin_pct,
        'feasibility_grade': feasibility_grade,
        'is_feasible': is_feasible,
        'tier_max_discount_pct': tier_max_disc,
        'hard_floor_margin_pct': HARD_FLOOR_MARGIN_PCT,
        'target_min_margin_pct': tier_target_margin,
    }


def compute_inspection_only_deferral() -> dict:
    """
    Enforces FixConnect INR 199 doorstep inspection fee protection when a customer
    defers or rejects all repair tiers:
    - Repair parts & labor = INR 0.00
    - Repair GST = INR 0.00
    - Booking fee = INR 0.00
    - Protected doorstep inspection fee payable = INR 199.00
    """
    return {
        'parts_cost_inr': ZERO,
        'labor_cost_inr': ZERO,
        'taxable_subtotal_inr': ZERO,
        'gst_amount_inr': ZERO,
        'booking_fee_inr': BOOKING_FEE_INR,
        'inspection_fee_inr': INSPECTION_FEE_INR,
        'inspection_offset_inr': ZERO,
        'final_payable_inr': INSPECTION_FEE_INR,
        'protection_rule': 'INSPECTION_FEE_199_PROTECTED',
    }


def build_tier_comparison_summary(tiers: Iterable) -> dict:
    """Builds side-by-side OEM vs Aftermarket vs Eco-Refurbished delta metrics."""
    rows = list(tiers)
    by_code = {}
    for row in rows:
        code = row.get('tier_code') if isinstance(row, dict) else row.tier_code
        by_code[code] = row

    def _val(obj, key):
        return obj.get(key) if isinstance(obj, dict) else getattr(obj, key)

    oem = by_code.get('OEM')
    oem_net = q2(_val(oem, 'net_payable_inr')) if oem is not None else None
    oem_warranty = int(_val(oem, 'warranty_days')) if oem is not None else None

    comparisons = []
    for row in rows:
        code = _val(row, 'tier_code')
        net = q2(_val(row, 'net_payable_inr'))
        warranty = int(_val(row, 'warranty_days'))
        savings_vs_oem = q2(oem_net - net) if oem_net is not None else ZERO
        savings_pct_vs_oem = (
            float(q2((savings_vs_oem / oem_net) * HUNDRED))
            if oem_net is not None and oem_net > ZERO
            else 0.0
        )
        warranty_delta_days = (warranty - oem_warranty) if oem_warranty is not None else 0
        comparisons.append({
            'tier_id': _val(row, 'id'),
            'tier_code': code,
            'tier_label': _val(row, 'tier_label'),
            'warranty_days': warranty,
            'warranty_delta_vs_oem_days': warranty_delta_days,
            'taxable_subtotal_inr': float(q2(_val(row, 'taxable_subtotal_inr'))),
            'gst_amount_inr': float(q2(_val(row, 'gst_amount_inr'))),
            'gross_repair_total_inr': float(q2(_val(row, 'gross_repair_total_inr'))),
            'inspection_offset_inr': float(q2(_val(row, 'inspection_offset_inr'))),
            'net_payable_inr': float(net),
            'savings_vs_oem_inr': float(savings_vs_oem),
            'savings_pct_vs_oem': savings_pct_vs_oem,
            'is_recommended': bool(_val(row, 'is_recommended')),
            'status': _val(row, 'status'),
        })

    return {
        'tier_count': len(comparisons),
        'booking_fee_inr': float(BOOKING_FEE_INR),
        'gst_rate_pct': float(GST_RATE_PCT),
        'inspection_fee_protected_inr': float(INSPECTION_FEE_INR),
        'comparisons': comparisons,
    }


def generate_quote_lock_hash(
    bundle_ref: str,
    revision_no: int,
    event_type: str,
    selected_tier_code: str | None,
    taxable_subtotal_inr: Decimal,
    gst_amount_inr: Decimal,
    final_payable_inr: Decimal,
    timestamp_iso: str,
) -> str:
    """Generates a deterministic 64-char SHA-256 lock hash for the revision ledger."""
    canonical = json.dumps(
        {
            'bundle_ref': str(bundle_ref),
            'revision_no': int(revision_no),
            'event_type': str(event_type),
            'selected_tier_code': selected_tier_code or 'NONE',
            'taxable_subtotal_inr': f"{q2(taxable_subtotal_inr):.2f}",
            'gst_amount_inr': f"{q2(gst_amount_inr):.2f}",
            'final_payable_inr': f"{q2(final_payable_inr):.2f}",
            'timestamp': str(timestamp_iso),
        },
        sort_keys=True,
        separators=(',', ':'),
    )
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()
