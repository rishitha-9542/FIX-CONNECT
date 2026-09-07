"""
FixConnect - Weibull Reliability & Component Hazard Rate Engine
===============================================================
Mathematical reliability modeling, Weibull probability distribution functions (PDF, CDF),
instantaneous hazard rate analysis (Bathtub Curve: infant mortality, random, wear-out),
Mean Time Between Failures (MTBF), and optimum preventive replacement scheduling.

Zero external scientific library dependencies - pure Python computational engine.
"""

import math
from typing import Dict, List, Tuple, Optional, Any


class WeibullReliabilityEngine:
    """
    Component failure rate and Weibull life data analysis engine.
    """

    # Empirical Weibull Parameters for Major Appliance Components:
    # beta: Shape parameter (<1 infant mortality, =1 random constant, >1 wearout)
    # eta: Characteristic life (Scale parameter in operating hours or cycles where 63.2% fail)
    # gamma: Location parameter (Failure-free operating life threshold)
    COMPONENT_RELIABILITY_MODELS = {
        'WASHING_MACHINE_DRUM_BEARINGS': {
            'beta_shape': 2.85,          # Strong wear-out characteristic (fatigue spalling)
            'eta_characteristic_cycles': 4200.0, # ~7-8 years at 1 cycle/day
            'gamma_location_cycles': 800.0,      # Minimum guaranteed life
            'unit': 'CYCLES',
            'cost_reactive_repair_inr': 2400.0,
            'cost_preventive_replace_inr': 1100.0
        },
        'AC_INVERTER_ROTARY_COMPRESSOR': {
            'beta_shape': 2.40,          # Mechanical wearout & motor insulation aging
            'eta_characteristic_hours': 35000.0, # ~10-12 years of seasonal cooling
            'gamma_location_hours': 4000.0,
            'unit': 'OPERATING_HOURS',
            'cost_reactive_repair_inr': 8500.0,
            'cost_preventive_replace_inr': 6200.0
        },
        'INVERTER_PCB_SMD_CAPACITORS': {
            'beta_shape': 1.65,          # Electrolyte evaporation / Arrhenius thermal acceleration
            'eta_characteristic_hours': 28000.0,
            'gamma_location_hours': 2500.0,
            'unit': 'OPERATING_HOURS',
            'cost_reactive_repair_inr': 3200.0,
            'cost_preventive_replace_inr': 850.0
        },
        'WASHER_DRAIN_PUMP_ASSEMBLY': {
            'beta_shape': 2.15,          # Magnetic rotor wear & lint contamination
            'eta_characteristic_cycles': 3600.0,
            'gamma_location_cycles': 600.0,
            'unit': 'CYCLES',
            'cost_reactive_repair_inr': 1450.0,
            'cost_preventive_replace_inr': 750.0
        },
        'MICROWAVE_MAGNETRON_TUBE': {
            'beta_shape': 2.10,          # Thorium tungsten cathode filament emission depletion
            'eta_characteristic_hours': 2500.0,  # Cooking hours
            'gamma_location_hours': 300.0,
            'unit': 'OPERATING_HOURS',
            'cost_reactive_repair_inr': 2100.0,
            'cost_preventive_replace_inr': 1200.0
        },
        'REFRIGERATOR_DEFROST_HEATER': {
            'beta_shape': 1.95,          # Thermal cyclic fatigue on calrod sheath
            'eta_characteristic_cycles': 8500.0, # Defrost cycles (~6-8 years)
            'gamma_location_cycles': 1200.0,
            'unit': 'CYCLES',
            'cost_reactive_repair_inr': 1600.0,
            'cost_preventive_replace_inr': 800.0
        }
    }

    def __init__(self):
        self._gamma_cache = {}

    def gamma_function(self, z: float) -> float:
        """
        Lanczos approximation for the Gamma function Gamma(z).
        Accurate to 10 decimal places.
        """
        if z < 0.5:
            # Reflection formula: Gamma(1-z) * Gamma(z) = pi / sin(pi*z)
            return math.pi / (math.sin(math.pi * z) * self.gamma_function(1.0 - z))

        z -= 1.0
        p = [
            0.99999999999980993,
            676.5203681218851,
            -1259.1392167224028,
            771.32342877765313,
            -176.61502916214059,
            12.507343278686905,
            -0.13857109585654012,
            9.9843695780195716e-6,
            1.5056327351493116e-7
        ]
        x = p[0]
        for i in range(1, len(p)):
            x += p[i] / (z + i)

        t = z + len(p) - 1.5
        return math.sqrt(2.0 * math.pi) * (t ** (z + 0.5)) * math.exp(-t) * x

    def calculate_weibull_metrics(self, component_name: str, current_usage: float) -> Dict[str, Any]:
        """
        Evaluate full Weibull life cycle metrics for a given component at its current age/usage:
        - Reliability R(t) = exp(-((t - gamma) / eta)^beta)
        - Cumulative Failure Probability F(t) = 1 - R(t)
        - Probability Density Function f(t)
        - Instantaneous Hazard Rate lambda(t) = f(t) / R(t)
        - Mean Time To Failure (MTTF) = gamma + eta * Gamma(1 + 1/beta)
        - Remaining Useful Life (RUL)
        """
        comp_key = component_name.strip().upper()
        if comp_key not in self.COMPONENT_RELIABILITY_MODELS:
            comp_key = 'WASHING_MACHINE_DRUM_BEARINGS'

        params = self.COMPONENT_RELIABILITY_MODELS[comp_key]
        beta = params['beta_shape']
        eta = params.get('eta_characteristic_cycles') or params.get('eta_characteristic_hours')
        gamma = params.get('gamma_location_cycles') or params.get('gamma_location_hours')
        unit = params['unit']

        # Effective age beyond failure-free threshold
        effective_t = max(0.0, current_usage - gamma)

        if effective_t <= 0.0:
            # Operating in guaranteed failure-free zone
            reliability = 1.0
            cdf_failure = 0.0
            hazard_rate = 0.0
            regime = "FAILURE_FREE_GUARANTEE_PERIOD"
        else:
            scaled = effective_t / eta
            # R(t) = exp(-(t/eta)^beta)
            reliability = math.exp(-(scaled ** beta))
            cdf_failure = 1.0 - reliability

            # Hazard rate: lambda(t) = (beta / eta) * (effective_t / eta)^(beta - 1)
            hazard_rate = (beta / eta) * (scaled ** (beta - 1.0))

            if beta < 0.95:
                regime = "INFANT_MORTALITY_EARLY_LIFE"
            elif 0.95 <= beta <= 1.05:
                regime = "CONSTANT_RANDOM_FAILURES_EXPONENTIAL"
            else:
                regime = "WEAR_OUT_AGING_FATIGUE"

        # Calculate theoretical MTTF: gamma + eta * Gamma(1 + 1/beta)
        gamma_val = self.gamma_function(1.0 + (1.0 / beta))
        mttf = gamma + (eta * gamma_val)

        remaining_useful_life = max(0.0, mttf - current_usage)
        percent_life_consumed = min(100.0, (current_usage / max(mttf, 1.0)) * 100.0)

        # Health Assessment
        health = "HEALTHY_LOW_RISK"
        if cdf_failure > 0.65 or remaining_useful_life < (mttf * 0.15):
            health = "CRITICAL_REPLACEMENT_IMMINENT"
        elif cdf_failure > 0.35:
            health = "ELEVATED_WEAR_MONITOR"

        return {
            "component": comp_key,
            "usage_units": unit,
            "current_usage": round(current_usage, 1),
            "weibull_beta_shape": beta,
            "weibull_eta_scale": eta,
            "weibull_gamma_threshold": gamma,
            "reliability_percent": round(reliability * 100.0, 2),
            "cumulative_failure_probability_percent": round(cdf_failure * 100.0, 2),
            "instantaneous_hazard_rate": round(hazard_rate, 6),
            "failure_regime": regime,
            "mean_time_to_failure_mttf": round(mttf, 1),
            "remaining_useful_life": round(remaining_useful_life, 1),
            "percent_life_consumed": round(percent_life_consumed, 1),
            "health_grade": health,
            "recommended_action": (
                "Schedule preventive overhaul to avoid catastrophic secondary damage"
                if health == "CRITICAL_REPLACEMENT_IMMINENT"
                else "Component operating normally within expected reliability curve"
            )
        }

    def calculate_optimum_replacement_interval(self, component_name: str) -> Dict[str, Any]:
        """
        Calculate cost-optimal preventive replacement age T_opt to minimize total cost per unit time:
        C(T) = (C_p * R(T) + C_u * F(T)) / Integral_0^T R(t) dt
        where C_p = preventive cost, C_u = unscheduled breakdown reactive cost.
        """
        comp_key = component_name.strip().upper()
        if comp_key not in self.COMPONENT_RELIABILITY_MODELS:
            comp_key = 'WASHING_MACHINE_DRUM_BEARINGS'

        params = self.COMPONENT_RELIABILITY_MODELS[comp_key]
        c_p = params['cost_preventive_replace_inr']
        c_u = params['cost_reactive_repair_inr']
        beta = params['beta_shape']
        eta = params.get('eta_characteristic_cycles') or params.get('eta_characteristic_hours')
        gamma = params.get('gamma_location_cycles') or params.get('gamma_location_hours')

        # If beta <= 1 (no wearout), preventive replacement is economically irrational
        if beta <= 1.0:
            return {
                "component": comp_key,
                "is_preventive_replacement_viable": False,
                "reason": "Component experiences constant or decreasing failure rate (beta <= 1). Run to failure is optimal."
            }

        # Numerical search for minimum cost per unit time
        best_t = gamma + (eta * 0.2)
        min_cost_rate = float('inf')

        # Test candidate intervals from 0.2*eta to 1.5*eta
        steps = 100
        step_size = (eta * 1.3) / steps

        running_integral = 0.0
        dt = step_size

        for i in range(1, steps + 1):
            t_cand = gamma + (i * step_size)
            eff_t = t_cand - gamma
            scaled = eff_t / eta
            rel = math.exp(-(scaled ** beta))
            cdf = 1.0 - rel

            running_integral += rel * dt
            mean_operating_time = gamma + running_integral

            # Expected cost = C_p * R(T) + C_u * F(T)
            expected_cost = (c_p * rel) + (c_u * cdf)
            cost_rate = expected_cost / max(mean_operating_time, 1.0)

            if cost_rate < min_cost_rate:
                min_cost_rate = cost_rate
                best_t = t_cand

        return {
            "component": comp_key,
            "unit": params['unit'],
            "cost_preventive_inr": c_p,
            "cost_unplanned_breakdown_inr": c_u,
            "optimal_replacement_age": round(best_t, 1),
            "minimum_cost_per_unit_usage": round(min_cost_rate, 4),
            "savings_vs_run_to_failure_percent": round(((c_u - (min_cost_rate * best_t)) / c_u) * 100.0, 1),
            "is_preventive_replacement_viable": True
        }


# Global singleton instance
weibull_reliability_engine = WeibullReliabilityEngine()
