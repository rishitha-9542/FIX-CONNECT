"""
FixConnect Ultra-Low Temperature (ULT) Cascade Refrigeration Service
====================================================================
Comprehensive engineering diagnostics and thermodynamic modeling for dual-stage
cascade refrigeration systems operating at -86°C (-123°F) for biomedical
vaccine storage, cryogenic bio-banking, and pharmaceutical lyophilization.

Features:
- Dual-Stage Cascade Thermodynamic Cycle:
  * High Stage (R404A / R449A / R290): Condenses at ambient +40°C, evaporates at -30°C
  * Cascade Condenser Heat Exchanger: Acts as low-stage condenser and high-stage evaporator
  * Low Stage (R170 Ethane / R508B / R23): Evaporates at -85°C, condenses in cascade HEX at -25°C
- Cascade Interstage Heat Exchanger Approach Temperature:
  * Pinch point delta T = T_cond_low - T_evap_high (Target: 3K to 5K)
  * Expansion tank pressure stabilization preventing low-stage static pressure over-limit (> 22 bar)
- Thermal Insulation & Static Hold-Over Time:
  * Polyurethane foam + Vacuum Insulated Panel (VIP) thermal conductivity (lambda ~ 0.005 W/m*K)
  * Warming curve modeling from -80°C to -50°C during total mains power loss
- Oil Management & Separator Migration:
  * Synthetic polyolester (POE) / alkylbenzene oil viscosity at cryogenic -85°C
  * Oil trap return loop heater activation
"""

import math
import datetime
from typing import Dict, List, Tuple, Any, Optional

STANDARD_ATMOSPHERE_KPA = 101.325


class CascadeRefrigerantPair:
    R449A_R170 = "r449a_high_r170_low"
    R404A_R508B = "r404a_high_r508b_low"
    R290_R170 = "r290_high_r170_low_natural"


class ULTCascadeThermodynamicCycle:
    """Models high-stage and low-stage refrigeration loops of a -86°C freezer."""

    def __init__(
        self,
        cabinet_volume_liters: float = 728.0,
        refrigerant_pair: str = CascadeRefrigerantPair.R449A_R170,
        target_temp_c: float = -80.0
    ):
        self.volume_l = cabinet_volume_liters
        self.refrigerant_pair = refrigerant_pair
        self.target_temp_c = target_temp_c

        # Typical operating pressures and temps
        self.high_stage_discharge_bar = 18.5
        self.high_stage_suction_bar = 1.6   # Evaporating at approx -30 deg C
        self.low_stage_discharge_bar = 14.2  # Condensing at approx -25 deg C
        self.low_stage_suction_bar = 0.8    # Evaporating at approx -88 deg C

        self.cabinet_current_temp_c = target_temp_c
        self.cascade_hex_pinch_delta_t_c = 4.2

    def evaluate_cascade_health(
        self,
        high_stage_discharge_p_bar: float,
        high_stage_suction_p_bar: float,
        low_stage_discharge_p_bar: float,
        low_stage_suction_p_bar: float,
        cascade_hex_temp_high_evap_c: float,
        cascade_hex_temp_low_cond_c: float,
        ambient_temp_c: float = 24.0
    ) -> Dict[str, Any]:
        """
        Assesses interstage thermal coupling, compressor compression ratios,
        and refrigerant charge sufficiency across both circuits.
        """
        # Compression ratios: r_p = P_discharge_abs / P_suction_abs
        p_high_d_abs = high_stage_discharge_p_bar + 1.013
        p_high_s_abs = max(0.2, high_stage_suction_p_bar + 1.013)
        cr_high = p_high_d_abs / p_high_s_abs

        p_low_d_abs = low_stage_discharge_p_bar + 1.013
        p_low_s_abs = max(0.1, low_stage_suction_p_bar + 1.013)
        cr_low = p_low_d_abs / p_low_s_abs

        # Cascade Heat Exchanger Approach Delta T
        pinch_delta_t = cascade_hex_temp_low_cond_c - cascade_hex_temp_high_evap_c

        defects = []
        severity = "normal"

        if pinch_delta_t > 8.0:
            defects.append(f"Cascade condenser heat exchanger fouling or poor oil return: Pinch Delta T {pinch_delta_t:.1f}°C exceeds 8.0°C limit.")
            severity = "critical"
        elif pinch_delta_t < 2.0:
            defects.append(f"Abnormally low inter-stage Delta T ({pinch_delta_t:.1f}°C): Potential low-stage undercharge or high-stage overfeeding.")
            severity = "warning"

        if cr_high > 12.0:
            defects.append(f"High-stage compression ratio {cr_high:.1f} dangerously elevated. High discharge temperature risks lubricating oil breakdown.")
            severity = "warning"

        if cr_low > 16.0:
            defects.append(f"Low-stage compression ratio {cr_low:.1f} extreme. Suction pressure {low_stage_suction_p_bar} bar may indicate capillary tube restriction.")
            severity = "critical"

        # Expansion tank static pressure check (standstill limit typically 21 bar)
        if low_stage_discharge_p_bar > 20.0:
            defects.append(f"Low-stage static head pressure {low_stage_discharge_p_bar} bar approaching safety relief burst valve (22 bar).")
            severity = "critical"

        return {
            "high_stage_compression_ratio": round(cr_high, 2),
            "low_stage_compression_ratio": round(cr_low, 2),
            "cascade_hex_pinch_delta_t_c": round(pinch_delta_t, 2),
            "refrigerant_pair": self.refrigerant_pair,
            "cabinet_temp_c": self.cabinet_current_temp_c,
            "defects": defects,
            "overall_health": "OPTIMAL_CASCADE_CYCLE" if not defects else ("CRITICAL_ATTENTION" if severity == "critical" else "WARNING")
        }

    def calculate_power_failure_holdover(
        self,
        current_temp_c: float = -80.0,
        warning_threshold_c: float = -50.0,
        ambient_temp_c: float = 25.0,
        door_openings_per_hour: int = 0
    ) -> Dict[str, Any]:
        """
        Calculates holdover time in hours before vaccine cabinet reaches -50°C
        during an electrical blackout. Uses transient lumped thermal capacitance
        with VIP (Vacuum Insulated Panel) thermal resistance.
        """
        # Thermal capacitance of cabinet contents (assuming 80% water equivalent in frozen samples)
        sample_mass_kg = self.volume_l * 0.45
        cp_ice = 2.09 # kJ/(kg*K)
        thermal_capacitance_kj_k = sample_mass_kg * cp_ice

        # Effective thermal conductance UA (W/K) of cabinet enclosure
        # VIP panels achieve exceptionally low UA ~ 1.8 W/K for 700L cabinet
        ua_w_k = 1.8 + door_openings_per_hour * 1.5
        ua_kj_h_k = (ua_w_k * 3600.0) / 1000.0

        # Warming differential equation: dT/dt = (UA / C) * (T_amb - T)
        # T(t) = T_amb - (T_amb - T_0) * exp(- (UA/C) * t)
        # Solve for t when T(t) = T_warn:
        # (T_amb - T_warn) / (T_amb - T_0) = exp(- (UA/C) * t)
        # t = - (C / UA) * ln( (T_amb - T_warn) / (T_amb - T_0) )
        num = ambient_temp_c - warning_threshold_c
        den = ambient_temp_c - current_temp_c

        ratio = num / max(0.001, den)
        if ratio <= 0 or ratio >= 1.0:
            holdover_hours = 0.0
        else:
            time_constant_hours = thermal_capacitance_kj_k / ua_kj_h_k
            holdover_hours = -time_constant_hours * math.log(ratio)

        return {
            "initial_temp_c": current_temp_c,
            "warning_threshold_c": warning_threshold_c,
            "ambient_temp_c": ambient_temp_c,
            "estimated_holdover_hours": round(max(0.1, holdover_hours), 1),
            "estimated_holdover_minutes": round(max(6.0, holdover_hours * 60.0), 0),
            "insulation_type": "Aerogel + Polyurethane VIP Composite",
            "compliance_status": "VACCINE_SAFE" if holdover_hours >= 6.0 else "INSUFFICIENT_THERMAL_MASS"
        }


# Singleton cascade service instance
cascade_refrigeration_service = ULTCascadeThermodynamicCycle()
