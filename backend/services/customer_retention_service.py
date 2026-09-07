"""
FIXCONNECT - Customer Retention & Appliance Lifecycle Service (backend/services/customer_retention_service.py)
Tracks preventive maintenance schedules, generates timely appliance upkeep reminders,
and calculates customer loyalty benefits across Vijayawada.
STRICT ZERO EXTERNAL API DEPENDENCY.
"""

from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any

MAINTENANCE_CYCLES_DAYS = {
    "Air Conditioner": 180,      # Semi-annual deep coil cleaning & gas pressure check
    "Washing Machine": 90,       # Quarterly descaling & inlet valve filter flush
    "Refrigerator": 180,         # Condenser coil dust cleaning & door gasket alignment
    "Water Purifier": 120,       # Sediment & carbon candle replacement
    "Microwave": 180,            # Waveguide cover & cavity grease cleaning
    "Laptop": 180                # Thermal paste re-application & heatsink dust extraction
}


class CustomerRetentionService:
    """
    Preventive Appliance Health & Customer Engagement Engine.
    """

    @classmethod
    def get_recommended_maintenance(
        cls,
        appliance_category: str,
        last_serviced_date: str
    ) -> Dict[str, Any]:
        """Calculates days until next recommended maintenance visit."""
        cycle_days = MAINTENANCE_CYCLES_DAYS.get(appliance_category, 180)

        try:
            last_dt = datetime.fromisoformat(last_serviced_date)
            if last_dt.tzinfo is None:
                last_dt = last_dt.replace(tzinfo=timezone.utc)
        except Exception:
            last_dt = datetime.now(timezone.utc) - timedelta(days=60)

        due_date = last_dt + timedelta(days=cycle_days)
        now = datetime.now(timezone.utc)
        days_remaining = (due_date - now).days

        is_due = days_remaining <= 0
        urgency = "HIGH" if days_remaining <= 0 else ("MEDIUM" if days_remaining <= 15 else "NORMAL")

        return {
            "appliance_category": appliance_category,
            "last_serviced_date": last_serviced_date,
            "recommended_cycle_days": cycle_days,
            "maintenance_due_date": due_date.strftime('%Y-%m-%d'),
            "days_remaining": max(0, days_remaining),
            "is_maintenance_due": is_due,
            "urgency": urgency,
            "suggested_action": f"Book standard preventive inspection (₹199 fixed doorstep visit, ₹0 booking fee)."
        }

    @classmethod
    def get_customer_appliance_health_summary(
        cls,
        customer_id: int,
        appliances: List[Dict[str, str]]
    ) -> Dict[str, Any]:
        """Returns comprehensive appliance health scorecard for customer profile."""
        cards = []
        for app in appliances:
            cat = app.get("category", "Washing Machine")
            last_date = app.get("last_service", "2026-06-01")
            cards.append(cls.get_recommended_maintenance(cat, last_date))

        due_count = sum(1 for c in cards if c["is_maintenance_due"])

        return {
            "customer_id": customer_id,
            "total_tracked_appliances": len(cards),
            "appliances_due_for_checkup": due_count,
            "appliance_cards": cards
        }
