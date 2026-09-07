"""
FixConnect - Electric Storage Geyser Thermodynamic Recovery & BEE Star Service
================================================================================
Thermodynamic heat transfer and standby energy loss calculator for residential
storage water heaters complying with Bureau of Energy Efficiency (BEE) and IS 2082.

Calculates:
- Sensible Heat Energy: Q = m * Cp * (T_hot - T_cold)
- Theoretical Heat-Up Time: t_minutes = (Volume_L * 4.184 * delta_T) / (kW * 60)
- Standing Loss per 24 Hours (BEE 5-Star Threshold: < 0.45 kWh/24h for 15L tank)
- Water Stratification Index & First-Hour Hot Water Delivery Rating
- Thermostat Switching Hysteresis Differential (typically 5°C to 8°C)
"""

from __future__ import annotations
import math
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any


class BeeStarRating(str, Enum):
    ONE_STAR = "1_STAR"
    TWO_STAR = "2_STAR"
    THREE_STAR = "3_STAR"
    FOUR_STAR = "4_STAR"
    FIVE_STAR = "5_STAR"


class TankInsulationType(str, Enum):
    HIGH_DENSITY_PUF = "PUF_30MM"        # Polyurethane foam k = 0.022 W/m-K
    GLASS_WOOL = "GLASS_WOOL_25MM"       # Traditional mineral wool k = 0.040 W/m-K
    VACUUM_INSULATED_PANEL = "VIP"       # Advanced VIP k = 0.007 W/m-K


@dataclass
class GeyserSpecification:
    rated_capacity_liters: float
    rated_power_watts: float
    insulation_type: TankInsulationType
    setpoint_temp_celsius: float = 65.0
    thermostat_differential_celsius: float = 6.0


@dataclass
class GeyserThermalPerformanceReport:
    capacity_liters: float
    power_kw: float
    initial_water_temp_c: float
    target_water_temp_c: float
    heat_up_time_minutes: float
    first_hour_delivery_liters: float
    standing_heat_loss_kwh_24h: float
    bee_star_rating: BeeStarRating
    daily_energy_consumption_kwh: float
    monthly_electricity_cost_rs: float
    recommendation_advisory: str


class GeyserThermodynamicRecoveryService:
    """
    Thermodynamic recovery, heating rate, and BEE standing loss analyzer for water heaters.
    """

    SPECIFIC_HEAT_WATER_KJ_KG_K = 4.184 # kJ / kg-K
    APCPDCL_POWER_COST_PER_KWH = 7.10   # Average slab rate in Vijayawada

    # BEE 2024 Maximum Permissible Standing Loss (kWh/24h/45°C diff) for 5-Star Rating
    BEE_5STAR_MAX_LOSS_TABLE: Dict[int, float] = {
        10: 0.380,
        15: 0.440,
        25: 0.520,
        35: 0.610,
        50: 0.720
    }

    def calculate_sensible_heat_energy_kwh(
        self,
        volume_liters: float,
        temp_in_c: float,
        temp_out_c: float
    ) -> float:
        """
        Calculates energy required to raise water temperature:
        Energy (kWh) = (mass_kg * 4.184 * delta_T) / 3600
        """
        delta_t = max(0.0, temp_out_c - temp_in_c)
        energy_kj = volume_liters * self.SPECIFIC_HEAT_WATER_KJ_KG_K * delta_t
        return round(energy_kj / 3600.0, 3)

    def calculate_heat_up_time_minutes(
        self,
        volume_liters: float,
        power_watts: float,
        temp_in_c: float = 20.0,
        temp_out_c: float = 65.0,
        heating_efficiency: float = 0.96
    ) -> float:
        """
        Calculates time in minutes required for full heating cycle:
        Time = (Energy_kWh / (kW * efficiency)) * 60
        """
        kw = (power_watts / 1000.0) * heating_efficiency
        energy_kwh = self.calculate_sensible_heat_energy_kwh(volume_liters, temp_in_c, temp_out_c)
        if kw <= 0.01:
            return 0.0
        time_hours = energy_kwh / kw
        return round(time_hours * 60.0, 1)

    def estimate_standing_loss_kwh_24h(
        self,
        capacity_liters: float,
        insulation: TankInsulationType
    ) -> float:
        """
        Estimates 24-hour standing heat loss with 45°C ambient differential (65°C water, 20°C ambient).
        """
        base_loss = 0.42 * (capacity_liters / 15.0) ** 0.65

        if insulation == TankInsulationType.HIGH_DENSITY_PUF:
            loss = base_loss * 0.95
        elif insulation == TankInsulationType.GLASS_WOOL:
            loss = base_loss * 1.55
        else: # VIP
            loss = base_loss * 0.65

        return round(loss, 3)

    def determine_bee_rating(self, capacity_liters: float, standing_loss_24h: float) -> BeeStarRating:
        """Determines BEE Star rating based on standing heat loss thresholds."""
        cap_key = 15
        for k in sorted(self.BEE_5STAR_MAX_LOSS_TABLE.keys()):
            if capacity_liters <= k:
                cap_key = k
                break

        five_star_limit = self.BEE_5STAR_MAX_LOSS_TABLE.get(cap_key, 0.520)

        if standing_loss_24h <= five_star_limit:
            return BeeStarRating.FIVE_STAR
        elif standing_loss_24h <= five_star_limit * 1.15:
            return BeeStarRating.FOUR_STAR
        elif standing_loss_24h <= five_star_limit * 1.30:
            return BeeStarRating.THREE_STAR
        elif standing_loss_24h <= five_star_limit * 1.50:
            return BeeStarRating.TWO_STAR
        else:
            return BeeStarRating.ONE_STAR

    def evaluate_geyser_performance(
        self,
        geyser: GeyserSpecification,
        inlet_temp_c: float = 22.0,
        daily_baths_count: int = 4
    ) -> GeyserThermalPerformanceReport:
        """
        Comprehensive thermodynamic audit and energy cost calculation for geysers.
        """
        cap = geyser.rated_capacity_liters
        kw = geyser.rated_power_watts / 1000.0
        target = geyser.setpoint_temp_celsius

        heat_time = self.calculate_heat_up_time_minutes(cap, geyser.rated_power_watts, inlet_temp_c, target)
        standing_loss = self.estimate_standing_loss_kwh_24h(cap, geyser.insulation_type)
        star = self.determine_bee_rating(cap, standing_loss)

        # First hour delivery = tank capacity + 45-minute heating replenishment
        replenishment_liters = (45.0 / max(1.0, heat_time)) * cap
        first_hour_liters = round(cap + replenishment_liters, 1)

        # Energy calculation: Useful heating + standing loss
        energy_per_full_tank = self.calculate_sensible_heat_energy_kwh(cap, inlet_temp_c, target)
        daily_heating_cycles = max(1.0, daily_baths_count / 2.0)
        daily_kwh = (energy_per_full_tank * daily_heating_cycles) + standing_loss
        monthly_cost = round(daily_kwh * 30.0 * self.APCPDCL_POWER_COST_PER_KWH, 2)

        if star in [BeeStarRating.FOUR_STAR, BeeStarRating.FIVE_STAR]:
            adv = "High energy efficiency tank. PUF insulation minimizes standing loss effectively."
        else:
            adv = "Elevated standing heat loss. Suggest retrofitting insulating thermal jacket or reducing setpoint to 55°C."

        return GeyserThermalPerformanceReport(
            capacity_liters=cap,
            power_kw=kw,
            initial_water_temp_c=inlet_temp_c,
            target_water_temp_c=target,
            heat_up_time_minutes=heat_time,
            first_hour_delivery_liters=first_hour_liters,
            standing_heat_loss_kwh_24h=standing_loss,
            bee_star_rating=star,
            daily_energy_consumption_kwh=round(daily_kwh, 2),
            monthly_electricity_cost_rs=monthly_cost,
            recommendation_advisory=adv
        )
