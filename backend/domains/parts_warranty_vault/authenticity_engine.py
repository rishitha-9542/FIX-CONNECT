"""
FIXCONNECT - Cryptographic OEM Seal Signer & Refrigerant Mass-Balance Compliance Engine
"""

import hashlib
import hmac
import os


VAULT_HMAC_SECRET = os.getenv('OEM_SEAL_SECRET', 'fixconnect-local-oem-seal-verifier').encode('utf-8')


def compute_seal_signature(part_sku: str, batch_code: str, serial_number: str) -> str:
    msg = f"{part_sku.upper()}|{batch_code.upper()}|{serial_number.upper()}".encode('utf-8')
    return hmac.new(VAULT_HMAC_SECRET, msg, hashlib.sha256).hexdigest()


def verify_seal_signature(part_sku: str, batch_code: str, serial_number: str, signature: str) -> bool:
    expected = compute_seal_signature(part_sku, batch_code, serial_number)
    return hmac.compare_digest(expected, str(signature or ''))


def evaluate_refrigerant_mass_balance(issued_g: float, charged_g: float, recovered_g: float) -> dict:
    """Evaluates EPA/CPCB mass-balance tolerance (flags unaccounted venting > 8%)."""
    loss = round(max(0.0, issued_g - charged_g - recovered_g), 1)
    loss_pct = round((loss / max(1.0, issued_g)) * 100.0, 2)
    status = 'VIOLATION_FLAGGED' if loss_pct > 8.0 else 'COMPLIANT'
    return {
        'unaccounted_loss_grams': loss,
        'loss_pct': loss_pct,
        'compliance_status': status,
    }
