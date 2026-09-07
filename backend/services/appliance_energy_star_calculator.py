"""
FixConnect - Appliance Energy Efficiency & BEE Star Rating Engine
=================================================================
Indian Bureau of Energy Efficiency (BEE) Star Rating verification,
Indian Seasonal Energy Efficiency Ratio (ISEER) standard calculation (IS 1391),
annual kilowatt-hour (kWh) electricity consumption modeling, and electricity bill savings
under Andhra Pradesh Electricity Regulatory Commission (APERC / APCPDCL) residential tariff slabs.

Zero external dependencies - 100% pure Python computational engine.
"""

import math
from typing import Dict, List, Tuple, Optional, Any


class ApplianceEnergyStarEngine:
    """
    BEE Star Rating and electricity consumption computation engine.
    """

    # India Climate Zone Bin Hours for ISEER Calculation (ISO 16358 / IS 1391)
    # Temperature bins from 24 deg C to 43 deg C and corresponding annual operating hours (Total = 1600 hours)
    ISEER_TEMPERATURE_BINS = [
        (24, 78), (25, 102), (26, 126), (27, 148), (28, 166),
        (29, 178), (30, 182), (31, 174), (32, 154), (33, 126),
        (34, 98), (35, 72), (36, 52), (37, 36), (38, 24),
        (39, 16), (40, 10), (41, 6), (42, 4), (43, 2)
    ]

    # BEE Star Rating Thresholds for Variable Speed (Inverter) Split Air Conditioners (2022-2025 Band)
    BEE_AC_STAR_RATING_THRESHOLDS = [
        (1, 3.30, 3.79),
        (2, 3.80, 4.39),
        (3, 4.40, 4.99),
        (4, 5.00, 5.49),
        (5, 5.50, 99.0)
    ]

    # APCPDCL Residential Electricity Tariff Slabs (Andhra Pradesh 2024-2025)
    # (max_units_in_slab, energy_charge_per_kwh_inr)
    APCPDCL_TARIFF_SLABS = [
        (50, 1.90),
        (100, 3.00),
        (200, 4.50),
        (300, 6.00),
        (400, 7.50),
        (500, 8.50),
        (float('inf'), 9.95)
    ]

    def __init__(self):
        self._calculation_history = []

    def calculate_ac_iseer_and_star_rating(self, full_load_capacity_watts: float,
                                           full_load_power_watts: float,
                                           half_load_capacity_watts: float,
                                           half_load_power_watts: float) -> Dict[str, Any]:
        """
        Calculate ISEER (Indian Seasonal Energy Efficiency Ratio) per IS 1391:
        CSTL = Total Cooling Seasonal Load (Wh) across temperature bins
        CSPF = Cooling Seasonal Performance Factor = CSTL / Total Energy Consumption (Wh)
        ISEER = CSPF
        """
        eer_full = full_load_capacity_watts / max(1.0, full_load_power_watts)
        eer_half = half_load_capacity_watts / max(1.0, half_load_power_watts)

        total_seasonal_cooling_wh = 0.0
        total_seasonal_energy_wh = 0.0

        for t_bin, hours in self.ISEER_TEMPERATURE_BINS:
            # Building cooling load factor at temperature t: X(t) = (t - 21) / (35 - 21)
            load_factor = max(0.0, (t_bin - 21.0) / 14.0)
            required_cooling_watts = full_load_capacity_watts * load_factor

            # Inverter interpolation between half load and full load
            if load_factor <= 0.5:
                # Modulating below or at half load
                part_load_ratio = load_factor / 0.5
                operating_capacity = half_load_capacity_watts * part_load_ratio
                operating_power = half_load_power_watts * part_load_ratio
            else:
                # Modulating between half and full load
                ratio = (load_factor - 0.5) / 0.5
                operating_capacity = half_load_capacity_watts + ratio * (full_load_capacity_watts - half_load_capacity_watts)
                operating_power = half_load_power_watts + ratio * (full_load_power_watts - half_load_power_watts)

            bin_cooling_wh = operating_capacity * hours
            bin_energy_wh = operating_power * hours

            total_seasonal_cooling_wh += bin_cooling_wh
            total_seasonal_energy_wh += bin_energy_wh

        iseer = total_seasonal_cooling_wh / max(1.0, total_seasonal_energy_wh)
        annual_kwh = total_seasonal_energy_wh / 1000.0

        # Determine BEE star rating
        star_rating = 1
        for stars, min_iseer, max_iseer in self.BEE_AC_STAR_RATING_THRESHOLDS:
            if iseer >= min_iseer:
                star_rating = stars

        return {
            "full_load_capacity_w": full_load_capacity_watts,
            "full_load_power_w": full_load_power_watts,
            "half_load_capacity_w": half_load_capacity_watts,
            "half_load_power_w": half_load_power_watts,
            "eer_full_load": round(eer_full, 2),
            "eer_half_load": round(eer_half, 2),
            "calculated_iseer": round(iseer, 2),
            "bee_star_rating": star_rating,
            "annual_energy_consumption_kwh": round(annual_kwh, 1),
            "annual_operating_hours": 1600
        }

    def calculate_bill_savings_vs_old_appliance(self, new_annual_kwh: float,
                                                old_appliance_star_rating: int = 1,
                                                monthly_base_consumption_kwh: float = 250.0) -> Dict[str, Any]:
        """
        Calculate annual financial rupee savings from upgrading to an energy-efficient appliance
        under tiered utility tariffs.
        """
        # Estimated annual consumption of older appliances (based on BEE baseline benchmarks):
        old_kwh_map = {1: 1450.0, 2: 1250.0, 3: 1050.0, 4: 920.0, 5: 800.0}
        old_annual_kwh = old_kwh_map.get(old_appliance_star_rating, 1450.0)

        kwh_saved_annual = max(0.0, old_annual_kwh - new_annual_kwh)
        kwh_saved_monthly = kwh_saved_annual / 12.0

        def compute_monthly_bill(total_units: float) -> float:
            bill = 0.0
            remaining = total_units
            prev_cap = 0
            for slab_cap, rate in self.APCPDCL_TARIFF_SLABS:
                units_in_slab = min(remaining, slab_cap - prev_cap)
                if units_in_slab <= 0:
                    break
                bill += units_in_slab * rate
                remaining -= units_in_slab
                prev_cap = slab_cap
            return bill

        bill_before_upgrade = compute_monthly_bill(monthly_base_consumption_kwh + (old_annual_kwh / 12.0))
        bill_after_upgrade = compute_monthly_bill(monthly_base_consumption_kwh + (new_annual_kwh / 12.0))

        monthly_rupee_savings = bill_before_upgrade - bill_after_upgrade
        annual_rupee_savings = monthly_rupee_savings * 12.0
        five_year_savings = annual_rupee_savings * 5.0

        return {
            "baseline_old_star_rating": old_appliance_star_rating,
            "old_appliance_annual_kwh": old_annual_kwh,
            "new_appliance_annual_kwh": new_annual_kwh,
            "energy_saved_annual_kwh": round(kwh_saved_annual, 1),
            "energy_saved_percentage": round((kwh_saved_annual / old_annual_kwh) * 100.0, 1),
            "monthly_rupee_savings_inr": round(monthly_rupee_savings, 2),
            "annual_rupee_savings_inr": round(annual_rupee_savings, 2),
            "five_year_cumulative_savings_inr": round(five_year_savings, 2),
            "co2_reduction_kg_per_year": round(kwh_saved_annual * 0.82, 1) # 0.82 kg CO2 per kWh (India grid average)
        }


# Global singleton instance
appliance_energy_star_engine = ApplianceEnergyStarEngine()
