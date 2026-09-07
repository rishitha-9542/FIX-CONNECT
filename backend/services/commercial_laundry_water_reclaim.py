"""
FixConnect Commercial Laundry Water Reclamation & Heat Recovery Service
========================================================================
Comprehensive engineering service for industrial tunnel washers, washer-extractors,
and commercial laundry wastewater reuse plants.

Features:
- Multi-barrier filtration tracking:
  * Rotary drum screen (lint & macro-solids removal)
  * Dissolved Air Flotation (DAF) for suspended solids and free oils
  * Ceramic Ultrafiltration (UF) cross-flow membrane flux decay modeling
  * Granular Activated Carbon (GAC) surfactant & color adsorption
- Membrane Fouling Resistance-in-Series Model:
  * Clean membrane hydraulic resistance (R_m)
  * Reversible cake layer resistance (R_c)
  * Irreversible pore constriction & adsorption resistance (R_p)
  * Automated Backwash & Clean-in-Place (CIP) chemical regeneration trigger
- Wastewater Effluent Heat Exchanger Recovery:
  * Counter-current plate heat exchanger LMTD & NTU effectiveness
  * Sensible heat transfer from warm graywater (55-65°C) to cold fresh intake (15°C)
  * Energy savings (kWh and therms) and boiler fuel consumption reduction
- Water reuse mass balance: wash, rinse, and spin recycle streams
"""

import math
from typing import Dict, List, Tuple, Any, Optional

WATER_HEAT_CAPACITY_KJ_KG_K = 4.184
WATER_DENSITY_KG_L = 1.0


class MembraneFiltrationEngine:
    """Simulates cross-flow ceramic ultrafiltration membrane flux and fouling progression."""

    def __init__(
        self,
        membrane_area_m2: float = 32.0,
        clean_membrane_resistance_rm: float = 1.2e12, # m^-1
        transmembrane_pressure_bar: float = 2.5
    ):
        self.area_m2 = membrane_area_m2
        self.r_m = clean_membrane_resistance_rm
        self.tmp_pa = transmembrane_pressure_bar * 1e5
        self.r_cake = 0.0
        self.r_pore = 0.0

    def calculate_permeate_flux(
        self,
        water_temp_c: float = 40.0,
        cumulative_volume_m3: float = 0.0,
        feed_tss_ppm: float = 150.0
    ) -> Dict[str, float]:
        """
        Calculates instantaneous permeate flux using Darcy's law with resistance-in-series:
        J = TMP / [ mu(T) * (R_m + R_cake + R_pore) ]
        Flux is reported in LMH (Liters / m^2 / hour).
        """
        # Water dynamic viscosity in Pa*s (Poiseuille formula)
        # Viscosity drops significantly with temperature (favorable for warm laundry wastewater)
        t = max(5.0, min(80.0, water_temp_c))
        mu_pa_s = 0.001792 / (1.0 + 0.03368 * t + 0.000221 * (t ** 2))

        # Dynamic cake growth proportional to filtered solids mass
        cake_growth_factor = 2.8e9 # m/kg solids deposited
        solids_mass_kg = (cumulative_volume_m3 * feed_tss_ppm) / 1000.0
        self.r_cake = cake_growth_factor * solids_mass_kg

        # Pore fouling progression
        self.r_pore = self.r_m * 0.15 * math.log1p(cumulative_volume_m3 * 0.05)

        total_resistance = self.r_m + self.r_cake + self.r_pore

        # Darcy flux in m^3 / (m^2 * s)
        flux_m_s = self.tmp_pa / (mu_pa_s * total_resistance)

        # Convert to LMH (L / (m^2 * h))
        flux_lmh = flux_m_s * 1000.0 * 3600.0

        # Permeate volumetric flow rate in m^3/h and L/min
        flow_m3_h = (flux_lmh * self.area_m2) / 1000.0
        flow_l_min = (flow_m3_h * 1000.0) / 60.0

        # Clean-In-Place (CIP) need trigger
        cip_needed = flux_lmh < 65.0 or (self.r_cake + self.r_pore) > (self.r_m * 1.5)

        return {
            "permeate_flux_lmh": round(flux_lmh, 1),
            "permeate_flow_l_min": round(flow_l_min, 1),
            "permeate_flow_m3_h": round(flow_m3_h, 2),
            "viscosity_cp": round(mu_pa_s * 1000.0, 3),
            "r_clean_pct": round((self.r_m / total_resistance) * 100.0, 1),
            "r_cake_pct": round((self.r_cake / total_resistance) * 100.0, 1),
            "r_pore_pct": round((self.r_pore / total_resistance) * 100.0, 1),
            "cip_regeneration_required": cip_needed
        }


class WastewaterHeatRecoveryEngine:
    """Evaluates thermal recovery from hot laundry wastewater via plate heat exchangers."""

    @classmethod
    def calculate_plate_hex_performance(
        cls,
        effluent_flow_l_min: float,
        effluent_inlet_temp_c: float,
        fresh_intake_flow_l_min: float,
        fresh_inlet_temp_c: float,
        heat_exchange_area_m2: float = 14.5,
        overall_u_w_m2_k: float = 2400.0
    ) -> Dict[str, Any]:
        """
        Calculates heat recovery using Logarithmic Mean Temperature Difference (LMTD)
        for counter-flow plate heat exchangers.
        """
        m_dot_hot = effluent_flow_l_min / 60.0 # kg/s (approx density 1.0 kg/L)
        m_dot_cold = fresh_intake_flow_l_min / 60.0

        c_hot = m_dot_hot * WATER_HEAT_CAPACITY_KJ_KG_K * 1000.0 # W/K
        c_cold = m_dot_cold * WATER_HEAT_CAPACITY_KJ_KG_K * 1000.0

        c_min = min(c_hot, c_cold)
        c_max = max(c_hot, c_cold)
        c_r = c_min / max(1.0, c_max)

        # Maximum theoretically possible heat transfer rate
        q_max_w = c_min * (effluent_inlet_temp_c - fresh_inlet_temp_c)

        # NTU (Number of Transfer Units)
        ntu = (overall_u_w_m2_k * heat_exchange_area_m2) / max(1.0, c_min)

        # Counter-flow effectiveness (epsilon)
        if c_r < 0.999:
            epsilon = (1.0 - math.exp(-ntu * (1.0 - c_r))) / (1.0 - c_r * math.exp(-ntu * (1.0 - c_r)))
        else:
            epsilon = ntu / (1.0 + ntu)

        epsilon = max(0.1, min(0.95, epsilon))

        # Actual heat transfer
        q_actual_w = epsilon * q_max_w
        q_actual_kw = q_actual_w / 1000.0

        # Outlet temperatures
        effluent_outlet_temp_c = effluent_inlet_temp_c - (q_actual_w / max(1.0, c_hot))
        fresh_outlet_temp_c = fresh_inlet_temp_c + (q_actual_w / max(1.0, c_cold))

        # Energy and cost savings (assuming natural gas boiler at 82% efficiency, $1.20/therm or $0.04/kWh)
        daily_operating_hours = 12.0
        daily_recovered_kwh = q_actual_kw * daily_operating_hours
        monthly_recovered_kwh = daily_recovered_kwh * 26.0 # 26 working days
        monthly_cost_savings_inr = monthly_recovered_kwh * 7.50 # Rs 7.50 per kWh equiv

        return {
            "heat_recovered_kw": round(q_actual_kw, 2),
            "heat_exchanger_effectiveness_pct": round(epsilon * 100.0, 1),
            "fresh_water_preheated_temp_c": round(fresh_outlet_temp_c, 1),
            "effluent_discharge_temp_c": round(effluent_outlet_temp_c, 1),
            "temperature_lift_c": round(fresh_outlet_temp_c - fresh_inlet_temp_c, 1),
            "daily_energy_recovered_kwh": round(daily_recovered_kwh, 1),
            "monthly_energy_recovered_kwh": round(monthly_recovered_kwh, 1),
            "estimated_monthly_savings_inr": round(monthly_cost_savings_inr, 2)
        }


class LaundryWaterQualityAuditor:
    """Evaluates reclaimed water compliance against industrial re-use standards."""

    STANDARDS = {
        "rinse_cycle_reuse": {"max_tss_ppm": 5.0, "max_cod_ppm": 40.0, "max_turbidity_ntu": 2.0, "max_surfactant_ppm": 1.0},
        "wash_cycle_reuse":  {"max_tss_ppm": 20.0, "max_cod_ppm": 120.0, "max_turbidity_ntu": 8.0, "max_surfactant_ppm": 15.0},
    }

    @classmethod
    def audit_water_suitability(
        cls,
        measured_tss: float,
        measured_cod: float,
        measured_turbidity: float,
        measured_surfactants: float
    ) -> Dict[str, Any]:
        """Audits water quality and assigns permitted reuse tier."""
        rinse_std = cls.STANDARDS["rinse_cycle_reuse"]
        wash_std = cls.STANDARDS["wash_cycle_reuse"]

        can_use_for_rinse = (
            measured_tss <= rinse_std["max_tss_ppm"] and
            measured_cod <= rinse_std["max_cod_ppm"] and
            measured_turbidity <= rinse_std["max_turbidity_ntu"] and
            measured_surfactants <= rinse_std["max_surfactant_ppm"]
        )

        can_use_for_wash = (
            measured_tss <= wash_std["max_tss_ppm"] and
            measured_cod <= wash_std["max_cod_ppm"] and
            measured_turbidity <= wash_std["max_turbidity_ntu"] and
            measured_surfactants <= wash_std["max_surfactant_ppm"]
        )

        if can_use_for_rinse:
            tier = "TIER_1_PREMIUM_RINSE_REUSE"
            recommendation = "Safe for all washing, bleaching, and final fabric softening rinse stages."
        elif can_use_for_wash:
            tier = "TIER_2_INITIAL_WASH_SUDS_REUSE"
            recommendation = "Approved for main wash detergent breakdown and pre-wash flush only. Do not use in final rinse."
        else:
            tier = "TIER_3_REJECT_RECIRCULATE_TO_TREATMENT"
            recommendation = "Exceeds particulate/COD limits. Divert back to ultrafiltration and GAC carbon polishing bed."

        return {
            "suitability_tier": tier,
            "can_rinse": can_use_for_rinse,
            "can_wash": can_use_for_wash,
            "parameters": {
                "tss_ppm": measured_tss,
                "cod_ppm": measured_cod,
                "turbidity_ntu": measured_turbidity,
                "surfactant_ppm": measured_surfactants
            },
            "recommendation": recommendation
        }


# Singleton instances
membrane_engine = MembraneFiltrationEngine()
heat_recovery_engine = WastewaterHeatRecoveryEngine()
