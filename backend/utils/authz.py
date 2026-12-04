"""
FIXCONNECT - Shared Object-Level Authorization (BOLA/IDOR) Helpers
Centralizes participant ownership checks and profile ID resolution across routes.
"""

from typing import Optional
from backend.extensions import db
from backend.models import Booking, User


def resolve_customer_id(user: User) -> Optional[int]:
    """Returns the Customer profile ID for a user if present."""
    return user.customer_profile.id if user and user.customer_profile else None


def resolve_technician_id(user: User) -> Optional[int]:
    """Returns the Technician profile ID for a user if present."""
    return user.technician_profile.id if user and user.technician_profile else None


def is_booking_participant(user: User, booking_or_id) -> bool:
    """
    Returns True when the user is an ADMIN, the booking's customer,
    or the booking's assigned technician.
    """
    if not user or not booking_or_id:
        return False
    if user.role == 'ADMIN':
        return True

    booking = (
        db.session.get(Booking, booking_or_id)
        if isinstance(booking_or_id, str)
        else booking_or_id
    )
    if not booking:
        return False

    cust_id = resolve_customer_id(user)
    tech_id = resolve_technician_id(user)

    if user.role == 'CUSTOMER' and cust_id is not None:
        return booking.customer_id == cust_id
    if user.role == 'TECHNICIAN' and tech_id is not None:
        return booking.technician_id == tech_id
    return False
