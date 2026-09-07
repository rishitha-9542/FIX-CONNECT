"""
FIXCONNECT - Helper Utilities
Generates realistic transaction IDs, booking numbers, and complaint references.
"""

import random
import time
from datetime import datetime


def generate_booking_id() -> str:
    """Generates unique booking reference, e.g. BK-4921."""
    num = random.randint(1000, 9999)
    return f"BK-{num}"


def generate_complaint_id() -> str:
    """Generates complaint ticket reference, e.g. CMP-582."""
    num = random.randint(500, 999)
    return f"CMP-{num}"


def generate_transaction_id() -> str:
    """Generates realistic internal transaction reference, e.g. TXN-FC-984210."""
    epoch_part = str(int(time.time()))[-4:]
    rand_part = random.randint(100, 999)
    return f"TXN-FC-{epoch_part}{rand_part}"


def format_currency_inr(amount: float) -> str:
    """Formats number to Indian Rupees format, e.g. ₹1,599."""
    try:
        amount_float = float(amount)
        return f"₹{amount_float:,.2f}".rstrip('0').rstrip('.')
    except (ValueError, TypeError):
        return "₹0"
