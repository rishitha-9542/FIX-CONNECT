"""
FIXCONNECT - Digital Warranty Cards Domain Package
"""

from backend.domains.digital_warranty_cards.models import (
    DigitalWarrantyPasscard,
    WarrantyCoveragePerk,
    WarrantyPreClaimCheck,
    WarrantyTransferRecord,
)

__all__ = [
    'DigitalWarrantyPasscard',
    'WarrantyTransferRecord',
    'WarrantyPreClaimCheck',
    'WarrantyCoveragePerk',
]
