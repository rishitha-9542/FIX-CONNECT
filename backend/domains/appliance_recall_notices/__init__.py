"""
FIXCONNECT - OEM Safety Recall Bulletins & Zero-Fee Remedy Campaigns (Domain 65)
"""

from backend.domains.appliance_recall_notices.models import (
    OemRecallBulletin,
    RecalledCustomerAsset,
    RecallSafetyDispatch,
    OemRecallClaim,
)

__all__ = [
    'OemRecallBulletin',
    'RecalledCustomerAsset',
    'RecallSafetyDispatch',
    'OemRecallClaim',
]
