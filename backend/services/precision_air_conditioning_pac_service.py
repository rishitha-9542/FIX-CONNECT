"""
FixConnect Precision Air Conditioning (PAC) & Data Center Cooling Service
========================================================================
Comprehensive thermal management and psychrometric analytics for Computer
Room Air Handlers (CRAH) and Precision Air Conditioners (PAC) deployed in
high-density mission-critical data center server rooms.

Features:
- Sensible Heat Ratio (SHR) Optimization:
  * SHR = Sensible Cooling / Total Cooling (Typically >= 0.90 for data centers to prevent unnecessary dehumidification)
- Electronic Expansion Valve (EEV) Stepper Motor PID Superheat Control:
  * Error e(t) = Measured_Superheat - Target_Superheat (Target ~ 5.0 K)
  * Discrete velocity PID formulation with anti-windup clamping (0 to 500 steps)
- ASHRAE TC 9.9 Thermal Environmental Envelope Compliance:
  * Recommended: 18.0°C to 27.0°C dry bulb, dew point 5.5°C to 15.0°C, max RH 60%
  * Allowable (Class A1): 15.0°C to 32.0°C
- Data Center Thermal Metrics:
  * Rack Cooling Index (RCI_HI and RCI_LO)
  * Return Temperature Index (RTI) evaluating air recirculation and bypass
  * Under-floor raised plenum static pressure balancing across perforated tiles
"""

import math
from typing import Dict, List, Tuple, Any, Optional


class ASHRAEEnvironmentalLimits:
    RECOMMENDED_MIN_TEMP_C = 18.0
    RECOMMENDED_MAX_TEMP_C = 27.0
    RECOMMENDED_MIN_DEW_POINT_C = 5.5
    RECOMMENDED_MAX_DEW_POINT_C = 15.0
    RECOMMENDED_MAX_RH_PCT = 60.0


class EEVSuperheatController:
    """Implements discrete velocity PID control for electronic expansion valves."""

    def __init__(
        self,
        target_superheat_k: float = 5.0,
        kp: float = 8.5,
        ki: float = 1.2,
        kd: float = 2.4,
        max_steps: int = 500
    ):
        self.target_sh = target_superheat_k
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.max_steps = max_steps

        self.current_step = 180
        self.prev_error = 0.0
        self.integral_sum = 0.0

    def compute_step_adjustment(
        self,
        measured_superheat_k: float,
        dt_seconds: float = 5.0
    ) -> int:
        """
        Calculates the new valve step position (0 = closed, 500 = fully open).
        If superheat is high -> open valve more to feed liquid.
        If superheat is low -> close valve to prevent liquid floodback to compressor.
        """
        error = measured_superheat_k - self.target_sh

        # Proportional term
        p_term = self.kp * error

        # Integral term with anti-windup
        self.integral_sum += error * dt_seconds
        self.integral_sum = max(-100.0, min(100.0, self.integral_sum))
        i_term = self.ki * self.integral_sum

        # Derivative term
        d_term = self.kd * ((error - self.prev_error) / max(0.1, dt_seconds))

        # Total control output adjustment
        total_output = p_term + i_term + d_term
        new_step = int(round(self.current_step + total_output * 0.1))

        # Clamp between 0 and max_steps
        self.current_step = max(0, min(self.max_steps, new_step))
        self.prev_error = error

        return self.current_step


class PrecisionAirConditioningDiagnostics:
    """Evaluates PAC unit psychrometrics, SHR, and data center rack air health."""

    @staticmethod
    def calculate_sensible_heat_ratio(
        sensible_cooling_kw: float,
        latent_cooling_kw: float
    ) -> Dict[str, float]:
        """
        Calculates Sensible Heat Ratio (SHR).
        SHR = Q_sensible / (Q_sensible + Q_latent)
        """
        total_cooling_kw = sensible_cooling_kw + max(0.0, latent_cooling_kw)
        if total_cooling_kw <= 0:
            return {"shr": 1.0, "sensible_kw": 0.0, "total_kw": 0.0}

        shr = sensible_cooling_kw / total_cooling_kw
        return {
            "sensible_cooling_kw": round(sensible_cooling_kw, 2),
            "latent_cooling_kw": round(latent_cooling_kw, 2),
            "total_cooling_kw": round(total_cooling_kw, 2),
            "shr": round(shr, 3)
        }

    @staticmethod
    def evaluate_ashrae_compliance(
        supply_air_temp_c: float,
        supply_dew_point_c: float,
        supply_rh_pct: float
    ) -> Dict[str, Any]:
        """Checks compliance with ASHRAE TC 9.9 thermal guidelines for data centers."""
        temp_ok = (ASHRAEEnvironmentalLimits.RECOMMENDED_MIN_TEMP_C <= supply_air_temp_c <= ASHRAEEnvironmentalLimits.RECOMMENDED_MAX_TEMP_C)
        dp_ok = (ASHRAEEnvironmentalLimits.RECOMMENDED_MIN_DEW_POINT_C <= supply_dew_point_c <= ASHRAEEnvironmentalLimits.RECOMMENDED_MAX_DEW_POINT_C)
        rh_ok = (supply_rh_pct <= ASHRAEEnvironmentalLimits.RECOMMENDED_MAX_RH_PCT)

        compliant = temp_ok and dp_ok and rh_ok

        alerts = []
        if not temp_ok:
            alerts.append(f"Temperature {supply_air_temp_c}°C outside recommended envelope [18.0, 27.0]°C.")
        if not dp_ok:
            alerts.append(f"Dew point {supply_dew_point_c}°C outside envelope [5.5, 15.0]°C (electrostatic discharge risk if dry, condensation risk if humid).")
        if not rh_ok:
            alerts.append(f"Relative humidity {supply_rh_pct}% exceeds 60% limit.")

        return {
            "compliant": compliant,
            "supply_air_temp_c": supply_air_temp_c,
            "supply_dew_point_c": supply_dew_point_c,
            "supply_rh_pct": supply_rh_pct,
            "alerts": alerts,
            "class_rating": "ASHRAE_A1_RECOMMENDED" if compliant else "OUT_OF_RECOMMENDED_SPEC"
        }

    @staticmethod
    def calculate_return_temperature_index(
        total_rack_airflow_cfm: float,
        total_crah_airflow_cfm: float,
        delta_t_racks_c: float,
        delta_t_crah_c: float
    ) -> Dict[str, Any]:
        """
        Return Temperature Index (RTI) measures the balance between CRAH air delivery and rack demand.
        RTI = (Airflow_Racks / Airflow_CRAH) * 100% = (Delta_T_CRAH / Delta_T_Racks) * 100%
        - RTI = 100%: Ideal flow match
        - RTI < 100%: Over-provisioned air / cold air bypass to return
        - RTI > 100%: Air recirculation / hot air recirculating to rack inlets
        """
        if total_crah_airflow_cfm <= 0:
            return {"rti_pct": 100.0, "status": "NO_CRAH_AIRFLOW"}

        rti_pct = (total_rack_airflow_cfm / total_crah_airflow_cfm) * 100.0

        if 95.0 <= rti_pct <= 105.0:
            status = "PERFECT_AIRFLOW_MATCH"
        elif rti_pct < 95.0:
            status = "BYPASS_AIR_EXCESS"
        else:
            status = "HOT_AIR_RECIRCULATION_DEFICIT"

        return {
            "rti_pct": round(rti_pct, 1),
            "status": status,
            "rack_airflow_cfm": total_rack_airflow_cfm,
            "crah_airflow_cfm": total_crah_airflow_cfm
        }


# Singleton instances
eev_controller = EEVSuperheatController()
pac_service = PrecisionAirConditioningDiagnostics()
