"""
FIXCONNECT - Multi-Party Settlement Waterfall & Section 194C TDS Split Engine
"""

import hashlib


def compute_settlement_waterfall(
    gross_collected_inr: float,
    parts_supplier_split_inr: float = 0.0,
    platform_commission_pct: float = 10.0,
    holdback_pct: float = 5.0,
    apply_tds: bool = True,
) -> dict:
    """Splits tax-inclusive collection into GST (18%), supplier split, platform commission, TDS, holdback, and tech payout."""
    base_taxable = round(gross_collected_inr / 1.18, 2)
    gst_bucket = round(gross_collected_inr - base_taxable, 2)
    commission = round(base_taxable * (platform_commission_pct / 100.0), 2)
    distributable = round(max(0.0, base_taxable - commission - parts_supplier_split_inr), 2)
    tds = round(distributable * 0.01, 2) if apply_tds else 0.0
    holdback = round(distributable * (holdback_pct / 100.0), 2)
    net_payout = round(max(0.0, distributable - tds - holdback), 2)

    return {
        'base_taxable_inr': base_taxable,
        'gst_bucket_inr': gst_bucket,
        'platform_commission_inr': commission,
        'parts_supplier_split_inr': parts_supplier_split_inr,
        'tds_withheld_inr': tds,
        'holdback_reserve_inr': holdback,
        'technician_net_payout_inr': net_payout,
    }


def generate_batch_utr_digest(batch_code: str, instruction_refs: list[str], total_payout_inr: float) -> str:
    payload = f"{batch_code}|{','.join(sorted(instruction_refs))}|{total_payout_inr:.2f}"
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()
