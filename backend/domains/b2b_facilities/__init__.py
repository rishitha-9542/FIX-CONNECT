"""
FIXCONNECT - B2B Enterprise Facility Management & Commercial Work Order Domain
Exports ORM models cleanly without importing routes at package initialization.
"""

from backend.domains.b2b_facilities.models import (
    B2BAccount,
    B2BConsolidatedInvoice,
    CommercialWorkOrder,
    FacilityAsset,
    FacilitySite,
)

__all__ = [
    'B2BAccount',
    'FacilitySite',
    'FacilityAsset',
    'CommercialWorkOrder',
    'B2BConsolidatedInvoice',
]
