"""
FIXCONNECT - Enterprise Predictive Maintenance & Appliance Reliability Modeling (backend/services/predictive_analytics_service.py)
Implements mathematical Weibull failure distributions, environmental stress multipliers (TDS / Grid Surge / Humidity),
Remaining Useful Life (RUL) estimation, and Repair vs. Replace economic decision analysis for Vijayawada homeowners.

STRICT ZERO EXTERNAL API DEPENDENCY (100% Offline Scientific Math).
"""

import math
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from datetime import datetime, timezone, timedelta


@dataclass
class WeibullParameters:
    beta_shape: float      # beta < 1: infant mortality, beta = 1: random failure, beta > 1: wearout
    eta_scale_days: float  # Characteristic life (days until 63.2% of population fails)
    minimum_life_days: float = 0.0


class PredictiveAnalyticsService:
    """Mathematical reliability & predictive maintenance analytics service."""

    # Characteristic Weibull parameters for major home appliance subsystems
    SUBSYSTEM_WEIBULL_MODELS: Dict[str, WeibullParameters] = {
        "WM_DRAIN_PUMP": WeibullParameters(beta_shape=2.2, eta_scale_days=1460.0),       # 4-year wearout
        "WM_INLET_VALVE": WeibullParameters(beta_shape=1.8, eta_scale_days=1095.0),      # 3-year calcification
        "WM_TUB_BEARINGS": WeibullParameters(beta_shape=2.8, eta_scale_days=2190.0),     # 6-year wearout
        "WM_HEATER_COIL": WeibullParameters(beta_shape=2.1, eta_scale_days=900.0),       # Hard water scale
        "RF_COMPRESSOR": WeibullParameters(beta_shape=3.1, eta_scale_days=3650.0),       # 10-year design
        "RF_DEFROST_HEATER": WeibullParameters(beta_shape=1.9, eta_scale_days=1825.0),   # 5-year cycle
        "RF_FAN_MOTOR": WeibullParameters(beta_shape=2.3, eta_scale_days=2555.0),        # 7-year design
        "AC_COMPRESSOR": WeibullParameters(beta_shape=2.9, eta_scale_days=2920.0),       # 8-year design
        "AC_RUN_CAPACITOR": WeibullParameters(beta_shape=2.4, eta_scale_days=1200.0),    # Grid surge stress
        "AC_OUTDOOR_FAN": WeibullParameters(beta_shape=2.0, eta_scale_days=1825.0),      # 5-year dust/heat
        "RO_MEMBRANE": WeibullParameters(beta_shape=2.5, eta_scale_days=540.0),          # 1.5-year TDS fouling
        "RO_BOOSTER_PUMP": WeibullParameters(beta_shape=2.1, eta_scale_days=1095.0),     # 3-year design
        "MW_MAGNETRON": WeibullParameters(beta_shape=2.3, eta_scale_days=2190.0),        # 6-year design
        "TV_LED_BACKLIGHT": WeibullParameters(beta_shape=2.6, eta_scale_days=1825.0)     # 5-year thermal wear
    }

    # Environmental stress coefficients for Krishna District / Vijayawada
    VIJAYAWADA_ENVIRONMENTAL_MULTIPLIERS = {
        "GROUNDWATER_TDS_STRESS": 2.35,      # High TDS (650-900 ppm) accelerates scale on heating & valves
        "GRID_VOLTAGE_SPIKE_STRESS": 1.75,   # Local grid surges accelerate electrolytic capacitor drying
        "SUMMER_THERMAL_STRESS": 1.45,       # Extreme summer heat (44C in May) stresses AC & fridge compressors
        "COASTAL_HUMIDITY_CORROSION": 1.30   # Salt & moisture accelerates aluminum condenser fin galvanic decay
    }

    @classmethod
    def calculate_cumulative_failure_probability(
        cls,
        subsystem_key: str,
        age_in_days: float,
        apply_vijayawada_stress: bool = True
    ) -> float:
        """
        Calculates Weibull Cumulative Distribution Function F(t):
        F(t) = 1 - exp( - (t / eta_adj) ^ beta )
        """
        model = cls.SUBSYSTEM_WEIBULL_MODELS.get(subsystem_key)
        if not model:
            # Generic wearout default
            model = WeibullParameters(beta_shape=2.0, eta_scale_days=1825.0)

        eta = model.eta_scale_days

        if apply_vijayawada_stress:
            # Adjust eta downwards depending on subsystem sensitivity
            if "HEATER" in subsystem_key or "INLET" in subsystem_key or "RO" in subsystem_key:
                eta /= cls.VIJAYAWADA_ENVIRONMENTAL_MULTIPLIERS["GROUNDWATER_TDS_STRESS"]
            elif "CAPACITOR" in subsystem_key or "PCB" in subsystem_key or "SMPS" in subsystem_key:
                eta /= cls.VIJAYAWADA_ENVIRONMENTAL_MULTIPLIERS["GRID_VOLTAGE_SPIKE_STRESS"]
            elif "COMPRESSOR" in subsystem_key:
                eta /= cls.VIJAYAWADA_ENVIRONMENTAL_MULTIPLIERS["SUMMER_THERMAL_STRESS"]

        t = max(0.0, age_in_days - model.minimum_life_days)
        if t <= 0:
            return 0.0

        fraction = t / eta
        exponent = math.pow(fraction, model.beta_shape)
        # Numerical guard
        exponent = min(50.0, exponent)
        prob = 1.0 - math.exp(-exponent)
        return round(prob, 4)

    @classmethod
    def estimate_remaining_useful_life(
        cls,
        category: str,
        subsystem_key: str,
        purchase_date_iso: str,
        maintenance_adherence_score: float = 0.8
    ) -> Dict[str, Any]:
        """
        Calculates Remaining Useful Life (RUL) in days and failure risk category.
        """
        try:
            p_date = datetime.fromisoformat(purchase_date_iso).date()
        except Exception:
            p_date = (datetime.now(timezone.utc) - timedelta(days=730)).date()

        now_date = datetime.now(timezone.utc).date()
        age_days = (now_date - p_date).days

        fail_prob = cls.calculate_cumulative_failure_probability(subsystem_key, age_days)

        # Maintenance mitigates failure probability
        adjusted_prob = round(fail_prob * (1.25 - (0.35 * maintenance_adherence_score)), 4)
        adjusted_prob = max(0.01, min(0.99, adjusted_prob))

        # Risk classification
        if adjusted_prob > 0.70:
            risk_tier = "CRITICAL_FAILURE_IMMINENT"
            action = "Urgent preventive overhaul or component replacement recommended."
            days_left = max(7, int((1.0 - adjusted_prob) * 120))
        elif adjusted_prob > 0.40:
            risk_tier = "ELEVATED_WEAR"
            action = "Schedule preventive cleaning and diagnostic electrical inspection."
            days_left = int((1.0 - adjusted_prob) * 365)
        else:
            risk_tier = "OPTIMAL_HEALTH"
            action = "Appliance operating within expected safe reliability thresholds."
            days_left = int((1.0 - adjusted_prob) * 730)

        return {
            "category": category,
            "subsystem": subsystem_key,
            "appliance_age_days": age_days,
            "appliance_age_years": round(age_days / 365.25, 1),
            "unadjusted_failure_probability": fail_prob,
            "environment_adjusted_failure_probability": adjusted_prob,
            "risk_tier": risk_tier,
            "estimated_remaining_useful_life_days": days_left,
            "recommended_action": action,
            "environmental_stressors": [
                "Krishna River TDS Scaling (TDS > 650 ppm)",
                "APSPDCL Summer Voltage Transients",
                "Monsoon Relative Humidity (85%+)"
            ]
        }

    @classmethod
    def evaluate_repair_vs_replace_decision(
        cls,
        appliance_category: str,
        appliance_age_years: float,
        repair_estimate_inr: float,
        original_purchase_price_inr: float,
        current_market_replacement_price_inr: float
    ) -> Dict[str, Any]:
        """
        Industry-standard '50% Rule' and Depreciated Economic Value analysis.
        If repair cost exceeds 50% of remaining depreciated value and age > 50% of expected lifespan,
        replacement is recommended over sinkhole repairs.
        """
        lifespan_matrix = {
            "Washing Machine": 9.0,
            "Refrigerator": 12.0,
            "Air Conditioner": 8.0,
            "Microwave": 7.0,
            "Water Purifier": 5.0,
            "Television": 6.0
        }
        expected_life = lifespan_matrix.get(appliance_category, 8.0)

        # Straight-line depreciation with 10% salvage floor
        depreciation_rate_annual = 0.90 / expected_life
        depreciated_value = max(
            original_purchase_price_inr * 0.10,
            original_purchase_price_inr * (1.0 - (depreciation_rate_annual * appliance_age_years))
        )

        repair_to_depreciated_ratio = repair_estimate_inr / max(1.0, depreciated_value)
        repair_to_replacement_ratio = repair_estimate_inr / max(1.0, current_market_replacement_price_inr)
        age_percent = (appliance_age_years / expected_life) * 100.0

        should_replace = (repair_to_depreciated_ratio > 0.50 and age_percent > 55.0) or repair_to_replacement_ratio > 0.45

        if should_replace:
            recommendation = "REPLACE_WITH_NEW"
            rationale = (
                f"Appliance has reached {age_percent:.0f}% of expected design lifespan ({expected_life} years). "
                f"Repair quote of ₹{repair_estimate_inr:.0f} represents {repair_to_depreciated_ratio*100:.0f}% "
                f"of its current depreciated economic value (₹{depreciated_value:.0f}). Modern 5-star inverter models "
                f"will save substantial electricity and provide fresh 5-10 year warranty."
            )
        else:
            recommendation = "PROCEED_WITH_REPAIR"
            rationale = (
                f"Appliance is economically viable ({age_percent:.0f}% lifespan). "
                f"Repair quote of ₹{repair_estimate_inr:.0f} is economical ({repair_to_replacement_ratio*100:.0f}% of new unit price). "
                f"Repairing extends useful life by an estimated 2 to 4 years under FixConnect 30-day warranty guarantee."
            )

        return {
            "category": appliance_category,
            "age_years": appliance_age_years,
            "expected_design_lifespan_years": expected_life,
            "current_depreciated_value_inr": round(depreciated_value, 2),
            "repair_estimate_inr": repair_estimate_inr,
            "replacement_price_inr": current_market_replacement_price_inr,
            "repair_to_depreciated_ratio": round(repair_to_depreciated_ratio, 2),
            "recommendation": recommendation,
            "detailed_rationale": rationale,
            "five_star_energy_savings_annual_inr": 2400.0 if should_replace else 0.0
        }
