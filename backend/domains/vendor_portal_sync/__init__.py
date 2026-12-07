"""
FIXCONNECT - Vendor Portal Sync & 3-Way Invoice Match Domain (Domain 40)
Handles supplier catalogs, live part stock reservations, substitutions, and PO/GRN/Invoice variance.
"""

from backend.domains.vendor_portal_sync.models import (
    VendorCatalogItem,
    VendorStockReservation,
    PartSubstitutionRule,
    ThreeWayMatchAudit,
)

__all__ = [
    'VendorCatalogItem',
    'VendorStockReservation',
    'PartSubstitutionRule',
    'ThreeWayMatchAudit',
]
