"""
FIXCONNECT - Reverse Logistics Spare Part Returns & Restocking Domain (Domain 48)
"""

from backend.domains.spare_returns.models import (
    SpareReturnAuthorization,
    ReturnHubInspection,
    TechnicianCreditMemo,
    DefectiveVendorClaim,
)

__all__ = [
    'SpareReturnAuthorization',
    'ReturnHubInspection',
    'TechnicianCreditMemo',
    'DefectiveVendorClaim',
]
