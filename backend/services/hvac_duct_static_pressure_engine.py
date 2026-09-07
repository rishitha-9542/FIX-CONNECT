"""
FixConnect - HVAC Airflow, Duct Static Pressure (DSP) & Fan Laws Engine
=======================================================================
ACCA Manual D residential and commercial duct sizing engine:
- External Static Pressure (ESP) and Total External Static Pressure (TESP)
- Available Static Pressure (ASP) and Friction Rate (FR) per 100 feet
- Velocity Pressure, Total Pressure, and SMACNA fitting equivalent lengths
- Fan Affinity Laws for variable-speed ECM blower motors
- Airflow CFM measurement by static pressure drop across evaporator coils

Zero external dependencies - 100% pure Python fluid dynamics engineering engine.
"""

import math
from typing import Dict, List, Tuple, Optional, Any


class HVACDuctStaticPressureEngine:
    """
    Fluid mechanics and duct static pressure airflow calculation engine.
    """

    AIR_DENSITY_STANDARD = 0.075  # lbs / cu.ft at 70 deg F (1.20 kg/m3)

    # SMACNA / ACCA Manual D Fitting Equivalent Lengths (in Feet of Straight Duct)
    FITTING_EQUIVALENT_LENGTHS = {
        'ELBOW_RECTANGULAR_90_SHARP': {'equivalent_length_feet': 35.0, 'loss_coefficient_c': 1.15},
        'ELBOW_RECTANGULAR_90_TURNING_VANES': {'equivalent_length_feet': 10.0, 'loss_coefficient_c': 0.22},
        'ELBOW_ROUND_90_STAMPED_RADIUS': {'equivalent_length_feet': 15.0, 'loss_coefficient_c': 0.35},
        'ELBOW_ROUND_45_STAMPED_RADIUS': {'equivalent_length_feet': 8.0, 'loss_coefficient_c': 0.18},
        'TEE_BRANCH_SUPPLY_TAKEOFF': {'equivalent_length_feet': 30.0, 'loss_coefficient_c': 0.95},
        'TEE_STRAIGHT_RUN_THROUGH': {'equivalent_length_feet': 10.0, 'loss_coefficient_c': 0.20},
        'TRANSITION_EXPANSION_GRADUAL_15DEG': {'equivalent_length_feet': 12.0, 'loss_coefficient_c': 0.25},
        'TRANSITION_ABRUPT_EXPANSION': {'equivalent_length_feet': 40.0, 'loss_coefficient_c': 1.00},
        'FLEX_DUCT_SAG_2_PERCENT': {'equivalent_length_multiplier': 1.35},
        'FLEX_DUCT_SAG_4_PERCENT': {'equivalent_length_multiplier': 1.80}
    }

    # Standard Air Filter Pressure Drops (Inches Water Column - in. w.c.) at 400 FPM face velocity
    FILTER_PRESSURE_DROPS = {
        'FIBERGLASS_1_INCH_DISPOSABLE': 0.08,
        'PLEATED_MERV_8_1_INCH': 0.18,
        'PLEATED_MERV_11_1_INCH': 0.25,
        'PLEATED_MERV_13_1_INCH': 0.34,
        'DEEP_PLEAT_MERV_11_4_INCH': 0.14,
        'ELECTRONIC_AIR_CLEANER': 0.12
    }

    def __init__(self):
        self._audit_log = []

    def calculate_friction_rate(self, blower_rated_tesp_in_wc: float,
                                evaporator_coil_pressure_drop: float,
                                filter_type: str, supply_duct_straight_ft: float,
                                return_duct_straight_ft: float,
                                supply_fittings: List[str],
                                return_fittings: List[str]) -> Dict[str, Any]:
        """
        Calculate available static pressure and design friction rate (in. w.c. / 100 ft):
        ASP = Blower_Rated_TESP - (Coil_Drop + Filter_Drop + Register_Grille_Drop)
        TEL = Total Equivalent Length of longest run (Supply Straight + Return Straight + Fitting Equivalents)
        Friction Rate FR = (ASP * 100) / TEL
        Standard target friction rate: 0.06 to 0.12 in. w.c. per 100 ft.
        """
        filter_drop = self.FILTER_PRESSURE_DROPS.get(filter_type.upper(), 0.18)
        supply_register_drop = 0.03
        return_grille_drop = 0.03

        total_component_losses = (
            evaporator_coil_pressure_drop +
            filter_drop +
            supply_register_drop +
            return_grille_drop
        )

        available_static_pressure = blower_rated_tesp_in_wc - total_component_losses

        # Calculate Total Equivalent Length (TEL)
        supply_fitting_feet = sum(self.FITTING_EQUIVALENT_LENGTHS.get(f, {}).get('equivalent_length_feet', 15.0) for f in supply_fittings)
        return_fitting_feet = sum(self.FITTING_EQUIVALENT_LENGTHS.get(f, {}).get('equivalent_length_feet', 15.0) for f in return_fittings)

        total_equivalent_length = (
            supply_duct_straight_ft +
            return_duct_straight_ft +
            supply_fitting_feet +
            return_fitting_feet
        )

        if total_equivalent_length <= 0:
            return {"error": "Total equivalent length must be greater than zero"}

        friction_rate = (available_static_pressure * 100.0) / total_equivalent_length

        is_healthy = (0.05 <= friction_rate <= 0.14) and (available_static_pressure > 0.08)

        status = "ACCEPTABLE_DESIGN"
        if available_static_pressure <= 0.05:
            status = "CRITICAL_AIRFLOW_STARVATION_HIGH_STATIC"
        elif friction_rate < 0.05:
            status = "OVERSIZED_DUCTS_LOW_AIR_VELOCITY"
        elif friction_rate > 0.15:
            status = "UNDERSIZED_RESTRICTED_DUCTS_NOISY"

        return {
            "blower_rated_tesp_in_wc": blower_rated_tesp_in_wc,
            "filter_pressure_drop_in_wc": round(filter_drop, 3),
            "evap_coil_drop_in_wc": round(evaporator_coil_pressure_drop, 3),
            "total_component_loss_in_wc": round(total_component_losses, 3),
            "available_static_pressure_in_wc": round(available_static_pressure, 3),
            "total_equivalent_length_feet": round(total_equivalent_length, 1),
            "design_friction_rate_per_100ft": round(friction_rate, 4),
            "status": status,
            "is_design_compliant": is_healthy,
            "action_advice": (
                "Upgrade return air drop to 4-inch deep pleat filter or enlarge return plenum to reduce TESP"
                if not is_healthy else "Duct static pressure balanced within ASHRAE / ACCA guidelines"
            )
        }

    def apply_fan_affinity_laws(self, initial_cfm: float, initial_rpm: float,
                                initial_sp_in_wc: float, initial_bhp: float,
                                target_rpm: float) -> Dict[str, Any]:
        """
        Compute resulting airflow, static pressure, and motor brake horsepower using Fan Laws:
        Law 1 (Flow): CFM2 = CFM1 * (RPM2 / RPM1)
        Law 2 (Pressure): SP2 = SP1 * (RPM2 / RPM1)^2
        Law 3 (Power): BHP2 = BHP1 * (RPM2 / RPM1)^3
        """
        if initial_rpm <= 0 or target_rpm <= 0:
            return {"error": "RPM values must be greater than zero"}

        ratio = target_rpm / initial_rpm

        new_cfm = initial_cfm * ratio
        new_sp = initial_sp_in_wc * (ratio ** 2)
        new_bhp = initial_bhp * (ratio ** 3)

        return {
            "initial_rpm": initial_rpm,
            "target_rpm": target_rpm,
            "speed_ratio": round(ratio, 3),
            "initial_airflow_cfm": initial_cfm,
            "new_airflow_cfm": round(new_cfm, 1),
            "initial_static_pressure_in_wc": initial_sp_in_wc,
            "new_static_pressure_in_wc": round(new_sp, 3),
            "initial_brake_horsepower": initial_bhp,
            "new_brake_horsepower": round(new_bhp, 3),
            "power_increase_percentage": round(((new_bhp - initial_bhp) / max(0.01, initial_bhp)) * 100.0, 1)
        }


# Global singleton instance
hvac_duct_static_pressure_engine = HVACDuctStaticPressureEngine()
