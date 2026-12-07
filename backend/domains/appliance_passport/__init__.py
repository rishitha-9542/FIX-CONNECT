"""
FIXCONNECT - Appliance Lifecycle, Digital Passport & Trade-In Domain (`appliance_passport`)
"""

from backend.domains.appliance_passport.models import (
    ApplianceOwnershipTransfer,
    ApplianceServiceEvent,
    CustomerAppliance,
    EWasteTradeInQuote,
)

__all__ = [
    'CustomerAppliance',
    'ApplianceServiceEvent',
    'ApplianceOwnershipTransfer',
    'EWasteTradeInQuote',
]
