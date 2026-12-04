"""
FIXCONNECT - Customer Preferences, Saved Addresses & Household Delegates Domain (`customer_prefs`)
Exports ORM models only.
"""

from backend.domains.customer_prefs.models import (
    BookingPreferenceTemplate,
    CustomerSavedAddress,
    HouseholdDelegate,
)

__all__ = [
    'CustomerSavedAddress',
    'HouseholdDelegate',
    'BookingPreferenceTemplate',
]
