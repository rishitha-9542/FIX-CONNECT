"""
FIXCONNECT - Serialized Parts Traceability, Custody Transition & Van Trunk Cap Engine
Reuses canonical InventoryBarcodingService without duplicating GS1/Code-128 checksum logic.
"""

from datetime import date, timedelta
from typing import Any, Dict

from backend.services.inventory_barcoding_service import inventory_barcoding_service


MAX_VAN_ACTIVE_SERIAL_CAP = 25

UNIT_CUSTODY_TRANSITIONS = {
    'IN_DEPOT': ('IN_VAN_STOCK', 'QUARANTINED'),
    'IN_VAN_STOCK': ('CONSUMED_ON_JOB', 'IN_DEPOT', 'QUARANTINED'),
    'CONSUMED_ON_JOB': ('QUARANTINED',),
    'QUARANTINED': ('IN_DEPOT', 'RETURNED_TO_VENDOR'),
    'RETURNED_TO_VENDOR': (),
}


def mint_gs1_serial_identity(sku: str, batch_number: str, sequence: int, year: int = 2026) -> Dict[str, Any]:
    """Delegates barcode generation and Code-128 Mod-103 checksum to InventoryBarcodingService."""
    return inventory_barcoding_service.generate_serialized_barcode(
        sku=sku,
        batch_number=batch_number,
        serial_sequence=sequence,
        manufacturing_year=year,
    )


def verify_barcode_authenticity(composite_barcode: str, expected_sku: str) -> Dict[str, Any]:
    """Delegates GS1 composite scan verification to InventoryBarcodingService."""
    return inventory_barcoding_service.verify_scanned_barcode(
        scanned_raw_string=composite_barcode,
        expected_sku=expected_sku,
    )


def can_transition_unit(current_status: str, target_status: str) -> bool:
    return target_status in UNIT_CUSTODY_TRANSITIONS.get(current_status, ())


def compute_warranty_expiry(install_date: date, warranty_months: int = 6) -> date:
    return install_date + timedelta(days=30 * int(warranty_months))
