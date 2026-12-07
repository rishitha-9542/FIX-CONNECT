"""
FIXCONNECT - GST Tax Splitter, Deterministic IRN Hash & GSTR-1 Compiler Engine
"""

import hashlib
import json


PLATFORM_SUPPLIER_GSTIN = '37AABCF9123K1Z5'  # Andhra Pradesh state code 37 (Vijayawada)


def split_gst_components(
    taxable_value_inr: float,
    gst_rate_pct: float,
    supplier_state_code: str,
    recipient_state_code: str,
) -> dict:
    """Computes intra-state CGST+SGST split vs inter-state IGST."""
    total_tax = round(taxable_value_inr * (gst_rate_pct / 100.0), 2)
    is_inter_state = supplier_state_code.zfill(2) != recipient_state_code.zfill(2)

    if is_inter_state:
        cgst, sgst, igst = 0.0, 0.0, total_tax
    else:
        half = round(total_tax / 2.0, 2)
        cgst = half
        sgst = round(total_tax - half, 2)
        igst = 0.0

    return {
        'is_inter_state': is_inter_state,
        'cgst_inr': cgst,
        'sgst_inr': sgst,
        'igst_inr': igst,
        'total_tax_inr': round(cgst + sgst + igst, 2),
        'total_invoice_inr': round(taxable_value_inr + cgst + sgst + igst, 2),
    }


def generate_irn_and_qr(
    invoice_number: str,
    filing_period: str,
    hsn_sac_code: str,
    total_invoice_inr: float,
    recipient_gstin: str | None = None,
) -> tuple[str, str]:
    canonical = f"{PLATFORM_SUPPLIER_GSTIN}|{invoice_number}|{filing_period}|{hsn_sac_code}|{total_invoice_inr:.2f}|{recipient_gstin or 'B2C'}"
    irn_hash = hashlib.sha256(canonical.encode('utf-8')).hexdigest()
    qr_payload = json.dumps({
        'SellerGstin': PLATFORM_SUPPLIER_GSTIN,
        'BuyerGstin': recipient_gstin or 'URP',
        'DocNo': invoice_number,
        'Period': filing_period,
        'HsnSac': hsn_sac_code,
        'TotInvVal': round(total_invoice_inr, 2),
        'Irn': irn_hash,
    }, separators=(',', ':'))
    return irn_hash, qr_payload


def compute_net_tax_liability(
    output_cgst: float,
    output_sgst: float,
    output_igst: float,
    eligible_itc_inr: float,
) -> dict:
    gross_output = round(output_cgst + output_sgst + output_igst, 2)
    itc_applied = round(min(gross_output, max(0.0, eligible_itc_inr)), 2)
    net_cash_payable = round(max(0.0, gross_output - itc_applied), 2)
    carry_forward_itc = round(max(0.0, eligible_itc_inr - itc_applied), 2)
    return {
        'gross_output_tax_inr': gross_output,
        'itc_utilized_inr': itc_applied,
        'net_cash_payable_inr': net_cash_payable,
        'carry_forward_itc_inr': carry_forward_itc,
    }
