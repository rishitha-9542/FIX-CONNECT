"""
FixConnect - HVAC Ductwork Airflow, Static Pressure & CFM Balancing Service
=============================================================================
Fluid dynamics and aerodynamic HVAC airflow calculation engine implementing:
- Darcy-Weisbach friction equation for circular and rectangular sheet metal ducts
- Colebrook-White friction factor calculation: 1/sqrt(f) = -2*log10( (e / 3.7*D) + 2.51/(Re*sqrt(f)) )
- Equal friction method (typically 0.08 to 0.10 in. w.g. per 100 ft)
- Static Pressure (SP), Velocity Pressure (VP), and Total Pressure (TP)
- Air changes per hour (ACH) and sensible heat capacity: Q = 1.08 * CFM * delta_T
- Air filter MERV 8/11/13 pressure drop degradation
"""

from __future__ import annotations
import math
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any


class DuctMaterialType(str, Enum):
    GALVANIZED_SHEET_STEEL = "GI_STEEL"   # Roughness epsilon = 0.0005 ft
    FLEXIBLE_METALLIC_DUCT = "FLEX_DUCT"  # Roughness epsilon = 0.0030 ft
    FIBERGLASS_DUCT_BOARD = "DUCT_BOARD"  # Roughness epsilon = 0.0015 ft
    SPIRAL_ROUND_DUCT = "SPIRAL_ROUND"    # Roughness epsilon = 0.0003 ft


class FilterMervRating(str, Enum):
    MERV_8_STANDARD = "MERV_8"            # Clean SP drop: 0.12 in. w.g.
    MERV_11_SUPERIOR = "MERV_11"          # Clean SP drop: 0.18 in. w.g.
    MERV_13_HOSPITAL_GRADE = "MERV_13"    # Clean SP drop: 0.28 in. w.g.


@dataclass
class DuctSegmentDimension:
    width_inches: float
    height_inches: float
    length_feet: float
    is_circular: bool = False
    diameter_inches: Optional[float] = None

    @property
    def hydraulic_diameter_inches(self) -> float:
        if self.is_circular and self.diameter_inches:
            return self.diameter_inches
        # De = 2 * a * b / (a + b)
        return (2.0 * self.width_inches * self.height_inches) / (self.width_inches + self.height_inches)

    @property
    def cross_sectional_area_sqft(self) -> float:
        if self.is_circular and self.diameter_inches:
            r = (self.diameter_inches / 2.0) / 12.0
            return math.pi * r * r
        return (self.width_inches * self.height_inches) / 144.0


@dataclass
class AirflowBalanceReport:
    airflow_cfm: float
    air_velocity_fpm: float
    velocity_pressure_in_wg: float
    friction_rate_per_100ft: float
    total_friction_loss_in_wg: float
    filter_pressure_drop_in_wg: float
    external_static_pressure_in_wg: float
    sensible_cooling_capacity_btu_hr: float
    sensible_cooling_tons: float
    is_velocity_noise_acceptable: bool
    status_advisory: str


class DuctworkAirflowCFPMService:
    """
    Precision aerodynamic airflow calculator for ducted split and package HVAC systems.
    """

    AIR_DENSITY_STANDARD = 0.075 # lbs / cu.ft at standard sea-level STP
    ROUGHNESS_FEET: Dict[DuctMaterialType, float] = {
        DuctMaterialType.GALVANIZED_SHEET_STEEL: 0.0005,
        DuctMaterialType.FLEXIBLE_METALLIC_DUCT: 0.0030,
        DuctMaterialType.FIBERGLASS_DUCT_BOARD: 0.0015,
        DuctMaterialType.SPIRAL_ROUND_DUCT: 0.0003
    }

    def calculate_air_velocity_fpm(self, airflow_cfm: float, area_sqft: float) -> float:
        """Calculates duct velocity in feet per minute (FPM = CFM / Area_sqft)."""
        if area_sqft <= 0.001:
            return 0.0
        return round(airflow_cfm / area_sqft, 1)

    def calculate_velocity_pressure(self, velocity_fpm: float) -> float:
        """
        Velocity Pressure (VP) in inches of water gauge:
        VP = (Velocity_FPM / 4005)^2
        """
        ratio = velocity_fpm / 4005.0
        return round(ratio * ratio, 3)

    def solve_colebrook_friction_factor(self, reynolds: float, relative_roughness: float) -> float:
        """
        Iterative solver for Colebrook-White friction factor equation:
        1 / sqrt(f) = -2 * log10( (e / (3.7 * D)) + (2.51 / (Re * sqrt(f))) )
        """
        if reynolds < 2300.0:
            # Laminar flow
            return 64.0 / max(1.0, reynolds)

        # Swamee-Jain explicit approximation as initial seed
        term1 = relative_roughness / 3.7
        term2 = 5.74 / math.pow(reynolds, 0.9)
        f_init = 0.25 / math.pow(math.log10(term1 + term2), 2)

        f = f_init
        for _ in range(5):
            sqrt_f = math.sqrt(max(0.005, f))
            rhs = -2.0 * math.log10((relative_roughness / 3.7) + (2.51 / (reynolds * sqrt_f)))
            f_new = 1.0 / (rhs * rhs)
            if abs(f_new - f) < 1e-5:
                break
            f = f_new

        return round(f, 4)

    def calculate_friction_loss_per_100ft(
        self,
        velocity_fpm: float,
        hydraulic_dia_inches: float,
        material: DuctMaterialType = DuctMaterialType.GALVANIZED_SHEET_STEEL
    ) -> float:
        """
        Darcy-Weisbach duct friction loss per 100 feet in inches of water gauge.
        Formula: Delta_P_100 = 12 * f * (100 / D_in) * (V / 4005)^2
        """
        d_ft = hydraulic_dia_inches / 12.0
        # Kinematic viscosity of standard air ~ 1.6e-4 sq.ft / sec
        v_fps = velocity_fpm / 60.0
        re = (v_fps * d_ft) / 1.6e-4

        roughness = self.ROUGHNESS_FEET.get(material, 0.0005)
        rel_roughness = roughness / d_ft

        f = self.solve_colebrook_friction_factor(re, rel_roughness)
        vp = self.calculate_velocity_pressure(velocity_fpm)

        loss_100 = (12.0 * f * (100.0 / hydraulic_dia_inches)) * vp
        return round(loss_100, 3)

    def evaluate_airflow_balance(
        self,
        airflow_cfm: float,
        duct: DuctSegmentDimension,
        filter_merv: FilterMervRating = FilterMervRating.MERV_8_STANDARD,
        filter_dirt_loading_pct: float = 20.0,
        temp_delta_celsius: float = 11.0
    ) -> AirflowBalanceReport:
        """
        Complete aerodynamic and thermodynamic balancing report for HVAC duct runs.
        """
        area = duct.cross_sectional_area_sqft
        vel_fpm = self.calculate_air_velocity_fpm(airflow_cfm, area)
        vp = self.calculate_velocity_pressure(vel_fpm)
        f_rate = self.calculate_friction_loss_per_100ft(vel_fpm, duct.hydraulic_diameter_inches)
        total_f_loss = round((f_rate * duct.length_feet) / 100.0, 3)

        # Filter pressure drop
        base_filter_drop = 0.12
        if filter_merv == FilterMervRating.MERV_11_SUPERIOR:
            base_filter_drop = 0.18
        elif filter_merv == FilterMervRating.MERV_13_HOSPITAL_GRADE:
            base_filter_drop = 0.28

        filter_drop = round(base_filter_drop * (1.0 + (filter_dirt_loading_pct / 100.0) * 1.5), 3)
        esp = round(total_f_loss + filter_drop + (vp * 1.2), 3)

        # Sensible cooling capacity: Q = 1.08 * CFM * delta_T_F
        delta_t_f = temp_delta_celsius * 1.8
        btu_hr = round(1.08 * airflow_cfm * delta_t_f, 1)
        tons = round(btu_hr / 12000.0, 2)

        # Velocity noise check: in residential branch ducts, vel should be <= 900 FPM
        is_quiet = vel_fpm <= 950.0
        if not is_quiet:
            advisory = f"High duct air velocity ({vel_fpm:.0f} FPM). Exceeds 900 FPM recommended branch limit. Aerodynamic whistling expected."
        elif esp > 0.65:
            advisory = f"High external static pressure ({esp:.2f} in. w.g.). Blower motor over-amping risk. Replace dirty filter or enlarge duct cross-section."
        else:
            advisory = "Optimal airflow balance. Velocity and static pressure are within ASHRAE standards."

        return AirflowBalanceReport(
            airflow_cfm=round(airflow_cfm, 1),
            air_velocity_fpm=vel_fpm,
            velocity_pressure_in_wg=vp,
            friction_rate_per_100ft=f_rate,
            total_friction_loss_in_wg=total_f_loss,
            filter_pressure_drop_in_wg=filter_drop,
            external_static_pressure_in_wg=esp,
            sensible_cooling_capacity_btu_hr=btu_hr,
            sensible_cooling_tons=tons,
            is_velocity_noise_acceptable=is_quiet,
            status_advisory=advisory
        )
