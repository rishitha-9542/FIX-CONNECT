"""
FixConnect - Psychrometric Moisture & Dehumidification Engineering Service
============================================================================
Atmospheric air psychrometric properties engine for coastal Andhra Pradesh (Krishna Delta).
Calculates:
- Vapor Pressure using Magnus-Tetens Formulation: e_sat(T) = 6.112 * exp((17.67 * T) / (T + 243.5))
- Dew Point Temperature (Td) from Dry-Bulb (Tdb) and Relative Humidity (RH)
- Humidity Ratio / Absolute Humidity: W = 0.62198 * (Pv / (P_atm - Pv))
- Enthalpy of Moist Air: h = 1.006*T + W*(2501 + 1.86*T) kJ/kg
- Sensible Heat Factor (SHF) = Sensible_Cooling / (Sensible_Cooling + Latent_Dehumidification)
- AC condensate drainage rate (Liters per hour LPH) in humid Vijayawada monsoon
"""

from __future__ import annotations
import math
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any


class DehumidificationComfortStatus(str, Enum):
    COMFORTABLE = "COMFORTABLE"           # 40% - 55% RH (Optimal health)
    MILD_HUMID = "MILD_HUMID"             # 56% - 65% RH (Acceptable)
    OPPRESSIVE_MUGGY = "OPPRESSIVE_MUGGY" # 66% - 80% RH (Mold risk / AC heavy latent load)
    TROPICAL_SATURATED = "SATURATED"      # > 80% RH (Severe condensation on coils)


@dataclass
class PsychrometricAirState:
    dry_bulb_temp_c: float
    relative_humidity_pct: float
    wet_bulb_temp_c: float
    dew_point_temp_c: float
    vapor_pressure_hpa: float
    saturation_vapor_pressure_hpa: float
    humidity_ratio_g_kg: float
    enthalpy_kj_kg: float
    specific_volume_m3_kg: float
    comfort_status: DehumidificationComfortStatus


@dataclass
class ACDehumidificationCapacityReport:
    airflow_cfm: float
    entering_air: PsychrometricAirState
    leaving_air: PsychrometricAirState
    sensible_capacity_kw: float
    latent_capacity_kw: float
    total_capacity_kw: float
    sensible_heat_factor_shf: float
    condensate_removal_rate_liters_per_hour: float
    recommended_ac_mode: str
    indoor_air_quality_notes: List[str]


class DehumidificationPsychrometricService:
    """
    Psychrometric property calculator and HVAC latent dehumidification analyzer.
    """

    ATMOSPHERIC_PRESSURE_HPA = 1013.25 # Standard sea level barometric pressure

    def calculate_saturation_vapor_pressure(self, temp_c: float) -> float:
        """
        Magnus-Tetens formula for saturation vapor pressure over liquid water:
        e_sat = 6.112 * exp( (17.67 * T) / (T + 243.5) ) in hPa
        """
        return round(6.112 * math.exp((17.67 * temp_c) / (temp_c + 243.5)), 3)

    def calculate_dew_point(self, temp_c: float, relative_humidity_pct: float) -> float:
        """
        Calculates Dew Point temperature in Celsius from dry bulb and RH.
        """
        rh = max(1.0, min(100.0, relative_humidity_pct))
        alpha = ((17.27 * temp_c) / (temp_c + 237.7)) + math.log(rh / 100.0)
        td = (237.7 * alpha) / (17.27 - alpha)
        return round(td, 1)

    def calculate_humidity_ratio(self, vapor_pressure_hpa: float, baro_press_hpa: float = 1013.25) -> float:
        """
        Calculates humidity ratio W in grams of water vapor per kg of dry air:
        W = 0.62198 * (Pv / (P - Pv)) * 1000
        """
        p_v = min(vapor_pressure_hpa, baro_press_hpa - 1.0)
        w = 0.62198 * (p_v / (baro_press_hpa - p_v)) * 1000.0
        return round(w, 2)

    def calculate_moist_air_enthalpy(self, temp_c: float, humidity_ratio_g_kg: float) -> float:
        """
        Calculates enthalpy h in kJ/kg dry air:
        h = (1.006 * T) + (W_kg * (2501.0 + 1.86 * T))
        """
        w_kg = humidity_ratio_g_kg / 1000.0
        h = (1.006 * temp_c) + (w_kg * (2501.0 + (1.86 * temp_c)))
        return round(h, 2)

    def evaluate_air_state(self, dry_bulb_c: float, rh_pct: float) -> PsychrometricAirState:
        """Evaluates full psychrometric properties of moist air."""
        e_sat = self.calculate_saturation_vapor_pressure(dry_bulb_c)
        e_act = round(e_sat * (rh_pct / 100.0), 3)
        dew_pt = self.calculate_dew_point(dry_bulb_c, rh_pct)
        w = self.calculate_humidity_ratio(e_act)
        h = self.calculate_moist_air_enthalpy(dry_bulb_c, w)

        # Approximate wet-bulb via Stull empirical equation
        tw = (dry_bulb_c * math.atan(0.151977 * math.sqrt(rh_pct + 8.313659)) +
              math.atan(dry_bulb_c + rh_pct) -
              math.atan(rh_pct - 1.676331) +
              (0.00391838 * math.pow(rh_pct, 1.5) * math.atan(0.023101 * rh_pct)) - 4.686035)

        # Specific volume v = (R_da * T) / (P - Pv)
        t_k = dry_bulb_c + 273.15
        p_pa = (self.ATMOSPHERIC_PRESSURE_HPA - e_act) * 100.0
        v_spec = (287.058 * t_k) / max(1.0, p_pa)

        # Comfort band
        if rh_pct < 55.0:
            stat = DehumidificationComfortStatus.COMFORTABLE
        elif rh_pct <= 65.0:
            stat = DehumidificationComfortStatus.MILD_HUMID
        elif rh_pct <= 80.0:
            stat = DehumidificationComfortStatus.OPPRESSIVE_MUGGY
        else:
            stat = DehumidificationComfortStatus.TROPICAL_SATURATED

        return PsychrometricAirState(
            dry_bulb_temp_c=round(dry_bulb_c, 1),
            relative_humidity_pct=round(rh_pct, 1),
            wet_bulb_temp_c=round(tw, 1),
            dew_point_temp_c=dew_pt,
            vapor_pressure_hpa=e_act,
            saturation_vapor_pressure_hpa=e_sat,
            humidity_ratio_g_kg=w,
            enthalpy_kj_kg=h,
            specific_volume_m3_kg=round(v_spec, 3),
            comfort_status=stat
        )

    def calculate_ac_dehumidification_rate(
        self,
        airflow_cfm: float,
        entering_temp_c: float,
        entering_rh_pct: float,
        leaving_temp_c: float = 12.0,
        leaving_rh_pct: float = 92.0
    ) -> ACDehumidificationCapacityReport:
        """
        Calculates sensible vs latent cooling split and moisture extraction in liters/hr.
        """
        state_in = self.evaluate_air_state(entering_temp_c, entering_rh_pct)
        state_out = self.evaluate_air_state(leaving_temp_c, leaving_rh_pct)

        # Mass flow rate of air: m_dot (kg/s) = (CFM * 0.000471947) / v_spec
        m_dot_kg_s = (airflow_cfm * 0.000471947) / state_in.specific_volume_m3_kg

        # Total cooling capacity = m_dot * (h_in - h_out)
        delta_h = max(0.0, state_in.enthalpy_kj_kg - state_out.enthalpy_kj_kg)
        q_total_kw = round(m_dot_kg_s * delta_h, 2)

        # Sensible capacity = m_dot * Cp * (T_in - T_out)
        delta_t = max(0.0, state_in.dry_bulb_temp_c - state_out.dry_bulb_temp_c)
        q_sensible_kw = round(m_dot_kg_s * 1.006 * delta_t, 2)

        # Latent capacity = Q_total - Q_sensible
        q_latent_kw = round(max(0.0, q_total_kw - q_sensible_kw), 2)
        shf = round(q_sensible_kw / max(0.01, q_total_kw), 2)

        # Condensate removal: Liters/hr = m_dot * (W_in - W_out)_kg * 3600
        delta_w_kg = max(0.0, (state_in.humidity_ratio_g_kg - state_out.humidity_ratio_g_kg) / 1000.0)
        condensate_lph = round(m_dot_kg_s * delta_w_kg * 3600.0, 2)

        notes = []
        if state_in.comfort_status in [DehumidificationComfortStatus.OPPRESSIVE_MUGGY, DehumidificationComfortStatus.TROPICAL_SATURATED]:
            mode = "DRY_DEHUMIDIFY_MODE"
            notes.append("High ambient humidity (>65% RH). Switch AC to 'Dry Mode' to slow blower and maximize moisture extraction.")
        else:
            mode = "COOL_NORMAL_MODE"
            notes.append("Ambient humidity within comfortable range. Standard cooling mode optimal.")

        if condensate_lph > 2.0:
            notes.append(f"Heavy condensate runoff ({condensate_lph:.1f} L/hr). Ensure gravity drain pipe is unblocked and sloped.")

        return ACDehumidificationCapacityReport(
            airflow_cfm=round(airflow_cfm, 1),
            entering_air=state_in,
            leaving_air=state_out,
            sensible_capacity_kw=q_sensible_kw,
            latent_capacity_kw=q_latent_kw,
            total_capacity_kw=q_total_kw,
            sensible_heat_factor_shf=shf,
            condensate_removal_rate_liters_per_hour=condensate_lph,
            recommended_ac_mode=mode,
            indoor_air_quality_notes=notes
        )
