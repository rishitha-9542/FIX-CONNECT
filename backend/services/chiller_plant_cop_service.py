"""
FixConnect - Central HVAC Chiller Plant COP, IPLV & Cooling Tower Service
===========================================================================
Thermodynamic efficiency and plant room optimization engine implementing
AHRI 550/590 standards for water-cooled centrifugal and magnetic-bearing chillers.

Calculates:
- Real-Time Coefficient of Performance: COP = Q_cooling_kW / P_electrical_kW
- kW/Ton Metric: kW/Ton = 3.51685 / COP
- Integrated Part Load Value (IPLV.IP):
  IPLV = 0.01*A + 0.42*B + 0.45*C + 0.12*D
  where A=100% load, B=75% load, C=50% load, D=25% load
- Cooling Tower Thermal Approach & Range: Approach = CWT - WBT, Range = HWT - CWT
- Chilled Water Reset (CHWR) temperature staging for monsoon and winter seasons
"""

from __future__ import annotations
import math
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any


class ChillerCompressorType(str, Enum):
    MAGNETIC_BEARING_CENTRIFUGAL = "MAG_BEARING" # Oil-free magnetic levitation (COP > 6.5)
    TRADITIONAL_CENTRIFUGAL = "CENTRIFUGAL"     # Hydrodynamic journal bearings (COP 5.5 - 6.2)
    TWIN_SCREW_WATER_COOLED = "WATER_SCREW"     # Rotary twin-screw (COP 4.5 - 5.5)
    AIR_COOLED_SCROLL = "AIR_SCROLL"            # Package air-cooled scroll (COP 3.0 - 3.8)


class ChillerOperatingEfficiencyBand(str, Enum):
    SUPER_EFFICIENT = "SUPER_EFFICIENT" # kW/Ton < 0.55 (World-class green building)
    STANDARD_OPTIMAL = "OPTIMAL"        # 0.55 - 0.70 kW/Ton (ECBC 2017 compliant)
    DEGRADED_MODERATE = "DEGRADED"      # 0.71 - 0.90 kW/Ton (Tube fouling / low delta-T)
    CRITICALLY_INEFFICIENT = "CRITICAL" # > 0.90 kW/Ton (Scale buildup / low refrigerant)


@dataclass
class ChillerSensorTelemetry:
    chiller_id: str
    chilled_water_supply_temp_c: float
    chilled_water_return_temp_c: float
    chilled_water_flow_gpm: float
    condenser_water_supply_temp_c: float
    condenser_water_return_temp_c: float
    condenser_water_flow_gpm: float
    ambient_wet_bulb_temp_c: float
    compressor_electrical_power_kw: float
    motor_vfd_speed_pct: float


@dataclass
class ChillerPlantEfficiencyReport:
    chiller_id: str
    cooling_capacity_tons: float
    electrical_power_kw: float
    cop_metric: float
    kw_per_ton: float
    efficiency_band: ChillerOperatingEfficiencyBand
    chilled_water_delta_t_c: float
    condenser_water_delta_t_c: float
    cooling_tower_approach_c: float
    cooling_tower_range_c: float
    low_delta_t_syndrome_flag: bool
    chilled_water_reset_target_c: float
    optimization_advisory: str


class ChillerPlantCOPService:
    """
    Central plant thermodynamic optimization engine for commercial shopping malls,
    hospitals, and municipal buildings in Vijayawada.
    """

    TON_TO_KW_THERMAL = 3.51685
    WATER_SPECIFIC_HEAT_CONSTANT_GPM = 500.0 # GPM * Delta_T_F * 500 = BTU/hr

    def calculate_cooling_tonnage(
        self,
        flow_gpm: float,
        chws_temp_c: float,
        chwr_temp_c: float
    ) -> float:
        """
        Calculates cooling thermal tonnage delivered by chilled water loop:
        Tons = (Flow_GPM * Delta_T_F * 500) / 12000 = (Flow_GPM * Delta_T_F) / 24
        """
        delta_t_c = max(0.0, chwr_temp_c - chws_temp_c)
        delta_t_f = delta_t_c * 1.8
        btu_hr = flow_gpm * delta_t_f * 500.0
        return round(btu_hr / 12000.0, 2)

    def calculate_cop(self, cooling_tons: float, electrical_kw: float) -> float:
        """
        Calculates Coefficient of Performance (COP):
        COP = Q_thermal_kW / P_electrical_kW = (Tons * 3.51685) / kW
        """
        if electrical_kw <= 0.1:
            return 0.0
        q_thermal_kw = cooling_tons * self.TON_TO_KW_THERMAL
        return round(q_thermal_kw / electrical_kw, 2)

    def calculate_kw_per_ton(self, cop: float) -> float:
        """Converts COP to imperial kW/Ton metric (kW/Ton = 3.51685 / COP)."""
        if cop <= 0.01:
            return 9.99
        return round(self.TON_TO_KW_THERMAL / cop, 3)

    def calculate_ahri_iplv(self, cop_100: float, cop_75: float, cop_50: float, cop_25: float) -> float:
        """
        Calculates AHRI 550/590 Integrated Part Load Value (IPLV):
        IPLV = 0.01*COP_100 + 0.42*COP_75 + 0.45*COP_50 + 0.12*COP_25
        """
        iplv = (0.01 * cop_100) + (0.42 * cop_75) + (0.45 * cop_50) + (0.12 * cop_25)
        return round(iplv, 2)

    def evaluate_plant_efficiency(self, telemetry: ChillerSensorTelemetry) -> ChillerPlantEfficiencyReport:
        """
        Comprehensive diagnostic audit of chiller and cooling tower loop.
        """
        chw_delta_c = telemetry.chilled_water_return_temp_c - telemetry.chilled_water_supply_temp_c
        cw_delta_c = telemetry.condenser_water_return_temp_c - telemetry.condenser_water_supply_temp_c
        tons = self.calculate_cooling_tonnage(telemetry.chilled_water_flow_gpm, telemetry.chilled_water_supply_temp_c, telemetry.chilled_water_return_temp_c)

        cop = self.calculate_cop(tons, telemetry.compressor_electrical_power_kw)
        kw_ton = self.calculate_kw_per_ton(cop)

        # Cooling tower approach = Entering water temp - Ambient wet bulb
        tower_approach = round(telemetry.condenser_water_supply_temp_c - telemetry.ambient_wet_bulb_temp_c, 2)
        tower_range = round(cw_delta_c, 2)

        # Low delta-T syndrome diagnosis (return water temp too low, wasting pumping energy)
        is_low_delta_t = chw_delta_c < 3.5

        # Efficiency classification
        if kw_ton <= 0.55:
            band = ChillerOperatingEfficiencyBand.SUPER_EFFICIENT
        elif kw_ton <= 0.70:
            band = ChillerOperatingEfficiencyBand.STANDARD_OPTIMAL
        elif kw_ton <= 0.90:
            band = ChillerOperatingEfficiencyBand.DEGRADED_MODERATE
        else:
            band = ChillerOperatingEfficiencyBand.CRITICALLY_INEFFICIENT

        # Chilled water reset logic (raise setpoint when outdoor conditions permit)
        chwr_target = 7.0
        if telemetry.ambient_wet_bulb_temp_c < 22.0:
            chwr_target = 8.5 # Winter / low ambient reset
        elif telemetry.ambient_wet_bulb_temp_c < 26.0:
            chwr_target = 7.8

        if is_low_delta_t:
            adv = "Low Delta-T Syndrome detected. 3-way control valves bypassing return water. Throttle bypass or balance AHU coil flows."
        elif tower_approach > 5.5:
            adv = "Elevated cooling tower approach. Tower fill nozzles clogged or fan airflow degraded. Descale cooling tower infill."
        elif band == ChillerOperatingEfficiencyBand.CRITICALLY_INEFFICIENT:
            adv = "High specific consumption (>0.9 kW/Ton). Heavy condenser tube limescale fouling. Perform mechanical tube brushing."
        else:
            adv = "Chiller plant operating at optimal part-load efficiency. Heat rejection and water flows balanced."

        return ChillerPlantEfficiencyReport(
            chiller_id=telemetry.chiller_id,
            cooling_capacity_tons=tons,
            electrical_power_kw=telemetry.compressor_electrical_power_kw,
            cop_metric=cop,
            kw_per_ton=kw_ton,
            efficiency_band=band,
            chilled_water_delta_t_c=round(chw_delta_c, 2),
            condenser_water_delta_t_c=round(cw_delta_c, 2),
            cooling_tower_approach_c=tower_approach,
            cooling_tower_range_c=tower_range,
            low_delta_t_syndrome_flag=is_low_delta_t,
            chilled_water_reset_target_c=chwr_target,
            optimization_advisory=adv
        )
