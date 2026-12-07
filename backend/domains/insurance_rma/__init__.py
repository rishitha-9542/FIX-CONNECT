"""
FIXCONNECT - Insurance Protection Plans & OEM RMA Domain Package
Only exports ORM models at package level to prevent circular route imports.
"""

from backend.domains.insurance_rma.models import (
    ProtectionPolicy,
    InsuranceClaim,
    RMAReturnOrder,
    VendorRMACreditNote,
)

__all__ = [
    'ProtectionPolicy',
    'InsuranceClaim',
    'RMAReturnOrder',
    'VendorRMACreditNote',
]
