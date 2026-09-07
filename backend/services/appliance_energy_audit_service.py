"""
FixConnect - Appliance Energy Audit & ISEER Efficiency Calculator Service
Calculates Bureau of Energy Efficiency (BEE) Star rating degradation,
Indian Seasonal Energy Efficiency Ratio (ISEER) for air conditioners,
and projected monthly electricity savings based on Andhra Pradesh Central Power
Distribution Company Limited (APCPDCL) domestic electricity tariff slabs.
"""

from typing import Dict, List, Any, Optional, Tuple


class ApplianceEnergyAuditService:
    """
    Consumer Energy Efficiency & Environmental Impact Advisory Engine.
    Quantifies kilowatt-hour (kWh) power waste caused by dirty coils,
    gas leaks, and degraded capacitors, translating energy loss into INR savings.
    """

    # APCPDCL (Andhra Pradesh Central Power Distribution Co.) Domestic Slabs
    # Slabs: Up to 100 kWh @ Rs 3.85, 101-200 kWh @ Rs 5.50, >200 kWh @ Rs 7.80
    APCPDCL_SLABS = [
        {"max_kwh": 100, "rate": 3.85},
        {"max_kwh": 200, "rate": 5.50},
        {"max_kwh": 999999, "rate": 7.80}
    ]

    # Baseline BEE ISEER Thresholds for 1.5 Ton Split Inverter AC
    BEE_ISEER_BENCHMARKS = {
        5: 5.00,  # 5-Star Inverter
        4: 4.50,  # 4-Star Inverter
        3: 3.80,  # 3-Star Inverter
        2: 3.30,  # 2-Star
        1: 3.10   # 1-Star
    }

    def calculate_iseer(self, cooling_capacity_watts: float, annual_power_consumption_kwh: float) -> Dict[str, Any]:
        """
        Calculates Indian Seasonal Energy Efficiency Ratio (ISEER):
        ISEER = Total Cooling Energy Output (CSTL Wh) / Total Electrical Input (CSEC Wh)
        For typical 1600 hours annual cooling season:
        CSTL = Capacity (W) * 1600 hours
        CSEC = Annual Consumption (kWh) * 1000
        """
        if annual_power_consumption_kwh <= 0:
            return {"iseer": 0.0, "star_rating": 1, "error": "Invalid power consumption"}

        cstl_wh = cooling_capacity_watts * 1600.0
        csec_wh = annual_power_consumption_kwh * 1000.0

        iseer = round(cstl_wh / csec_wh, 2)

        # Determine Star Rating
        star = 1
        for s in [5, 4, 3, 2, 1]:
            if iseer >= self.BEE_ISEER_BENCHMARKS[s]:
                star = s
                break

        return {
            "cooling_capacity_watts": cooling_capacity_watts,
            "annual_kwh": annual_power_consumption_kwh,
            "iseer": iseer,
            "bee_star_rating": star,
            "energy_class": f"{star}-STAR ENERGY EFFICIENT"
        }

    def compute_power_waste_from_dirt_and_gas_loss(
        self,
        nominal_kw: float,
        daily_running_hours: float,
        coil_dirt_severity: str = "MODERATE",  # CLEAN, LIGHT, MODERATE, SEVERE
        refrigerant_shortage_pct: float = 0.0
    ) -> Dict[str, Any]:
        """
        Calculates extra electricity consumed per month due to operating inefficiencies:
        - Dirty indoor/outdoor coils increase head pressure by 15% - 35%
        - Low gas causes longer compressor runtimes to meet thermostat setpoint (+20% - 40%)
        """
        dirt_penalties = {
            "CLEAN": 0.0,
            "LIGHT": 0.08,      # +8% power draw
            "MODERATE": 0.20,   # +20% power draw
            "SEVERE": 0.35      # +35% power draw
        }

        dirt_penalty = dirt_penalties.get(coil_dirt_severity.upper(), 0.15)
        gas_penalty = (refrigerant_shortage_pct / 100.0) * 0.5  # 20% gas loss = +10% duty cycle

        total_inefficiency = dirt_penalty + gas_penalty
        operating_kw = nominal_kw * (1.0 + total_inefficiency)

        # Monthly 30-day consumption
        monthly_hours = daily_running_hours * 30.0
        nominal_monthly_kwh = round(nominal_kw * monthly_hours, 1)
        actual_monthly_kwh = round(operating_kw * monthly_hours, 1)
        wasted_kwh = round(actual_monthly_kwh - nominal_monthly_kwh, 1)

        # APCPDCL bill calculation
        nominal_cost = self._calculate_apcpdcl_bill(nominal_monthly_kwh)
        actual_cost = self._calculate_apcpdcl_bill(actual_monthly_kwh)
        monthly_rupee_savings = round(actual_cost - nominal_cost, 2)

        return {
            "nominal_monthly_kwh": nominal_monthly_kwh,
            "actual_monthly_kwh": actual_monthly_kwh,
            "wasted_monthly_kwh": wasted_kwh,
            "power_draw_increase_pct": round(total_inefficiency * 100.0, 1),
            "estimated_monthly_bill_current_inr": actual_cost,
            "estimated_monthly_bill_serviced_inr": nominal_cost,
            "projected_monthly_savings_inr": monthly_rupee_savings,
            "payback_months_for_deep_clean": round(499.0 / max(1.0, monthly_rupee_savings), 1)
        }

    def _calculate_apcpdcl_bill(self, total_kwh: float) -> float:
        """Helper to calculate APCPDCL tiered electricity bill."""
        cost = 0.0
        remaining = total_kwh

        if remaining <= 100:
            cost += remaining * 3.85
        elif remaining <= 200:
            cost += (100 * 3.85) + ((remaining - 100) * 5.50)
        else:
            cost += (100 * 3.85) + (100 * 5.50) + ((remaining - 200) * 7.80)

        # Add fixed meter charges and electricity duty (6%)
        cost = cost * 1.06
        return round(cost, 2)


# Global singleton instance
appliance_energy_audit_service = ApplianceEnergyAuditService()
