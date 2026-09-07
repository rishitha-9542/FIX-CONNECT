"""
FixConnect - Dynamic Demand Elasticity & Seasonal Pricing Engine
Calculates seasonal surge multipliers based on Vijayawada climate
(monsoon humidity, extreme 44°C summer heatwaves) and cultural peak events
(Dasara Kanaka Durga Bhavani Deeksha festival demand).
"""

from datetime import datetime, date
from typing import Dict, List, Any, Optional, Tuple


class DynamicPricingEngine:
    """
    Algorithmic pricing adjustments for field service capacity balancing.
    Protects service availability during severe peak demand while providing
    off-peak discounts for budget-conscious customers in Andhra Pradesh.
    """

    # Seasonal index by month for Vijayawada (1 = Jan, 12 = Dec)
    # May-June: Extreme heatwave (up to 44°C), AC demand surges 300%
    # July-August: Krishna river monsoon humidity, coil condensation & mold
    # October: Navaratri / Dasara (Kanaka Durga Temple celebration surge)
    MONTHLY_DEMAND_INDEX = {
        1: 1.00,  # Jan (Sankranti winter, moderate)
        2: 1.05,  # Feb
        3: 1.25,  # Mar (Pre-summer warming)
        4: 1.50,  # Apr (Summer peak)
        5: 1.65,  # May (Heatwave peak)
        6: 1.45,  # Jun (Late summer)
        7: 1.15,  # Jul (Monsoon rain)
        8: 1.10,  # Aug (Monsoon humidity)
        9: 1.10,  # Sep
        10: 1.30, # Oct (Dasara Festive Surge)
        11: 1.00, # Nov
        12: 1.00  # Dec
    }

    # Special festival dates in Vijayawada (e.g. Dasara Navaratri)
    FESTIVAL_CALENDAR = {
        "DASARA_NAVARATRI": {"month": 10, "start_day": 10, "end_day": 20, "multiplier": 1.20, "name": "Vijayawada Kanaka Durga Dasara Utsavalu"},
        "SANKRANTI": {"month": 1, "start_day": 13, "end_day": 16, "multiplier": 1.15, "name": "Andhra Pedda Panduga (Sankranti)"}
    }

    def evaluate_demand_surge(
        self,
        appliance_type: str,
        current_active_bookings_in_ward: int,
        available_technicians_in_ward: int,
        target_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Computes composite surge multiplier (Range 1.00x to 1.35x max cap).
        Fairness guardrail: Platform strictly caps maximum surge at 1.35x.
        """
        dt = target_date or datetime.now()
        month = dt.month
        day = dt.day

        # 1. Base Seasonal Multiplier
        base_season = self.MONTHLY_DEMAND_INDEX.get(month, 1.00)
        if appliance_type.upper() != "AIR_CONDITIONER":
            # Other appliances have flatter seasonal variance
            base_season = 1.00 + ((base_season - 1.00) * 0.4)

        # 2. Festival Surge Check
        festival_mult = 1.00
        active_festival = None
        for fest_key, info in self.FESTIVAL_CALENDAR.items():
            if info["month"] == month and info["start_day"] <= day <= info["end_day"]:
                festival_mult = info["multiplier"]
                active_festival = info["name"]
                break

        # 3. Supply / Demand Capacity Ratio in Ward
        if available_technicians_in_ward <= 0:
            capacity_ratio = 2.0  # High pressure
        else:
            capacity_ratio = current_active_bookings_in_ward / float(available_technicians_in_ward)

        capacity_mult = 1.00
        if capacity_ratio >= 3.0:
            capacity_mult = 1.20
        elif capacity_ratio >= 2.0:
            capacity_mult = 1.10

        # Combine multipliers
        raw_combined = base_season * festival_mult * capacity_mult
        # Enforce statutory cap at 1.35x to prevent customer exploitation
        final_multiplier = round(min(1.35, max(1.00, raw_combined)), 2)

        return {
            "appliance_type": appliance_type,
            "evaluation_date": dt.isoformat(),
            "month": month,
            "seasonal_multiplier": base_season,
            "festival_detected": active_festival,
            "festival_multiplier": festival_mult,
            "capacity_utilization_ratio": round(capacity_ratio, 2),
            "capacity_multiplier": capacity_mult,
            "composite_surge_multiplier": final_multiplier,
            "is_surge_active": final_multiplier > 1.05
        }

    def compute_adjusted_labor_price(
        self,
        base_labor_inr: float,
        appliance_type: str,
        current_active_bookings_in_ward: int,
        available_technicians_in_ward: int,
        is_repeat_warranty: bool = False,
        target_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Calculates final labor charge.
        CRITICAL: Under 30-Day Guarantee, surge multiplier NEVER applies (stays Rs. 0.00)!
        """
        if is_repeat_warranty:
            return {
                "base_labor": base_labor_inr,
                "surge_multiplier": 1.00,
                "surge_amount": 0.0,
                "final_labor_inr": 0.0,
                "notes": "30-Day FixConnect Guarantee: 100% Free Revisit, Zero Surge"
            }

        surge_info = self.evaluate_demand_surge(
            appliance_type,
            current_active_bookings_in_ward,
            available_technicians_in_ward,
            target_date
        )

        mult = surge_info["composite_surge_multiplier"]
        final_labor = round(base_labor_inr * mult, 2)
        surge_diff = round(final_labor - base_labor_inr, 2)

        return {
            "base_labor": base_labor_inr,
            "surge_multiplier": mult,
            "surge_amount": surge_diff,
            "final_labor_inr": final_labor,
            "surge_breakdown": surge_info
        }


# Global singleton instance
dynamic_pricing_engine = DynamicPricingEngine()
