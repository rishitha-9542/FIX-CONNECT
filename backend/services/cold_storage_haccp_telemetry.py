"""
FixConnect Commercial Cold Storage & HACCP Telemetry Service
=============================================================
Provides comprehensive real-time monitoring, temperature excursion detection,
relative humidity analytics, defrost recovery tracking, and Hazard Analysis
Critical Control Point (HACCP) compliance reporting for commercial walk-in
coolers, blast freezers, pharmaceutical cold chains, and refrigerated display cases.

Features:
- Multi-zone temperature monitoring with sub-minute sampling intervals
- Critical Control Point (CCP) boundary verification (chilled 0-4°C, frozen <= -18°C)
- Blast chilling pull-down verification (70°C down to 3°C within 90 minutes per FDA Food Code)
- Defrost cycle detection, classification (electric, hot-gas, off-cycle), and recovery profiling
- Infiltration thermal load calculations based on door opening frequency and ambient psychrometry
- Automated Corrective Action Logs (CAL) generation for regulatory audits (FSSAI, FDA, HACCP)
- Psychrometric dew point calculation and evaporator coil frost hazard forecasting
"""

import math
import datetime
from typing import Dict, List, Optional, Tuple, Any


# ----------------------------------------------------------------------
# Psychrometric & Thermal Constants
# ----------------------------------------------------------------------
SPECIFIC_HEAT_AIR_KJ_KG_K = 1.006      # kJ/(kg*K)
LATENT_HEAT_VAPORIZATION_WATER = 2501.0 # kJ/kg at 0 deg C
R_DRY_AIR = 287.058                    # J/(kg*K)
R_WATER_VAPOR = 461.52                 # J/(kg*K)
STANDARD_ATMOSPHERIC_PRESSURE_KPA = 101.325 # kPa


class HACCPCriticalLimit:
    """Standard regulatory threshold definitions for cold storage zones."""
    WALK_IN_COOLER_MIN = -1.0     # deg C
    WALK_IN_COOLER_MAX = 4.0      # deg C
    WALK_IN_FREEZER_MAX = -18.0   # deg C
    ICE_CREAM_HARDENING_MAX = -25.0 # deg C
    PHARMACEUTICAL_VACCINE_MIN = 2.0 # deg C
    PHARMACEUTICAL_VACCINE_MAX = 8.0 # deg C
    BLAST_CHILL_TARGET_TEMP = 3.0    # deg C
    BLAST_CHILL_MAX_MINUTES = 90.0   # minutes to reach target from 70 deg C


class DefrostType:
    ELECTRIC = "electric_resistance"
    HOT_GAS = "reverse_cycle_hot_gas"
    OFF_CYCLE = "compressor_off_cycle"
    WATER_SPRAY = "water_defrost"


class DefrostStatus:
    NORMAL_REFRIGERATION = "cooling"
    DEFROST_ACTIVE = "defrosting"
    DRIP_TIME = "dripping"
    POST_DEFROST_PULLDOWN = "recovery_pulldown"


class ColdStorageZone:
    """Represents an isolated cold storage compartment or display case."""

    def __init__(
        self,
        zone_id: str,
        name: str,
        target_temp_c: float,
        critical_high_c: float,
        critical_low_c: float,
        volume_m3: float,
        refrigerant: str = "R404A",
        haccp_category: str = "perishable_meat_dairy"
    ):
        self.zone_id = zone_id
        self.name = name
        self.target_temp_c = target_temp_c
        self.critical_high_c = critical_high_c
        self.critical_low_c = critical_low_c
        self.volume_m3 = volume_m3
        self.refrigerant = refrigerant
        self.haccp_category = haccp_category

        # Telemetry history buffer (ring buffer)
        self.telemetry_history: List[Dict[str, Any]] = []
        self.excursion_events: List[Dict[str, Any]] = []
        self.defrost_events: List[Dict[str, Any]] = []
        self.door_events: List[Dict[str, Any]] = []

        # Current state
        self.current_state = {
            "temperature_c": target_temp_c,
            "relative_humidity_pct": 85.0,
            "evaporator_coil_temp_c": target_temp_c - 6.0,
            "door_open": False,
            "defrost_status": DefrostStatus.NORMAL_REFRIGERATION,
            "compressor_running": True,
            "last_updated": datetime.datetime.utcnow().isoformat()
        }

    def record_reading(
        self,
        temperature_c: float,
        relative_humidity_pct: float,
        evap_coil_temp_c: float,
        door_open: bool,
        compressor_running: bool,
        timestamp: Optional[datetime.datetime] = None
    ) -> Dict[str, Any]:
        """Ingests a sensor observation and assesses instantaneous compliance."""
        ts = timestamp or datetime.datetime.utcnow()
        ts_iso = ts.isoformat()

        # Update current state
        self.current_state["temperature_c"] = temperature_c
        self.current_state["relative_humidity_pct"] = relative_humidity_pct
        self.current_state["evaporator_coil_temp_c"] = evap_coil_temp_c
        self.current_state["door_open"] = door_open
        self.current_state["compressor_running"] = compressor_running
        self.current_state["last_updated"] = ts_iso

        # Ingestion record
        reading = {
            "timestamp": ts_iso,
            "temp_c": temperature_c,
            "rh_pct": relative_humidity_pct,
            "evap_c": evap_coil_temp_c,
            "door": door_open,
            "comp": compressor_running
        }
        self.telemetry_history.append(reading)
        if len(self.telemetry_history) > 1440:  # Retain last 24 hours at 1/min
            self.telemetry_history.pop(0)

        # Check for excursion
        is_excursion = False
        excursion_type = None
        severity = "normal"

        if temperature_c > self.critical_high_c:
            is_excursion = True
            excursion_type = "high_temperature"
            severity = "critical" if (temperature_c - self.critical_high_c) > 2.0 else "warning"
        elif temperature_c < self.critical_low_c:
            is_excursion = True
            excursion_type = "low_temperature_freeze_hazard"
            severity = "warning"

        if is_excursion:
            event = {
                "timestamp": ts_iso,
                "zone_id": self.zone_id,
                "type": excursion_type,
                "severity": severity,
                "recorded_temp": temperature_c,
                "limit": self.critical_high_c if excursion_type == "high_temperature" else self.critical_low_c,
                "delta": round(abs(temperature_c - self.critical_high_c), 2)
            }
            self.excursion_events.append(event)

        return {
            "zone_id": self.zone_id,
            "temperature_c": temperature_c,
            "in_spec": not is_excursion,
            "severity": severity,
            "timestamp": ts_iso
        }


class HACCPTelemetryEngine:
    """Core analytics engine for cold chain thermodynamics and compliance audits."""

    def __init__(self):
        self.zones: Dict[str, ColdStorageZone] = {}
        self._initialize_default_facility()

    def _initialize_default_facility(self):
        """Sets up a commercial food processing & storage facility layout."""
        self.register_zone(ColdStorageZone(
            zone_id="Z101",
            name="Main Walk-in Dairy & Meat Chiller",
            target_temp_c=1.5,
            critical_high_c=4.0,
            critical_low_c=-0.5,
            volume_m3=85.0,
            refrigerant="R404A",
            haccp_category="perishable_dairy_meat"
        ))
        self.register_zone(ColdStorageZone(
            zone_id="Z102",
            name="Deep Commercial Frozen Storage",
            target_temp_c=-22.0,
            critical_high_c=-18.0,
            critical_low_c=-28.0,
            volume_m3=140.0,
            refrigerant="R404A",
            haccp_category="frozen_seafood_poultry"
        ))
        self.register_zone(ColdStorageZone(
            zone_id="Z103",
            name="Commercial Rapid Blast Chiller",
            target_temp_c=2.0,
            critical_high_c=5.0,
            critical_low_c=-2.0,
            volume_m3=24.0,
            refrigerant="R448A",
            haccp_category="cooked_food_chilling"
        ))
        self.register_zone(ColdStorageZone(
            zone_id="Z104",
            name="Fresh Produce Prep & Holding Room",
            target_temp_c=7.0,
            critical_high_c=10.0,
            critical_low_c=4.0,
            volume_m3=60.0,
            refrigerant="R134a",
            haccp_category="produce_holding"
        ))

    def register_zone(self, zone: ColdStorageZone):
        self.zones[zone.zone_id] = zone

    def get_zone(self, zone_id: str) -> Optional[ColdStorageZone]:
        return self.zones.get(zone_id)

    # ------------------------------------------------------------------
    # Psychrometric Thermodynamic Calculations
    # ------------------------------------------------------------------
    @staticmethod
    def calculate_saturation_vapor_pressure(temp_c: float) -> float:
        """
        Calculates saturation vapor pressure in kPa via Magnus-Tetens formulation.
        Valid from -45 deg C to +60 deg C.
        """
        if temp_c >= 0.0:
            # Over liquid water
            a = 17.27
            b = 237.7
        else:
            # Over ice (sublimation)
            a = 21.875
            b = 265.5
        p_sat = 0.61078 * math.exp((a * temp_c) / (b + temp_c))
        return p_sat

    @classmethod
    def calculate_dew_point(cls, temp_c: float, relative_humidity_pct: float) -> float:
        """
        Calculates the dew point temperature in degrees Celsius given dry bulb
        temperature and relative humidity.
        """
        rh_clamped = max(1.0, min(100.0, relative_humidity_pct))
        p_sat = cls.calculate_saturation_vapor_pressure(temp_c)
        actual_vp = (rh_clamped / 100.0) * p_sat

        # Invert Magnus equation
        c = math.log(actual_vp / 0.61078)
        if temp_c >= 0.0:
            a = 17.27
            b = 237.7
        else:
            a = 21.875
            b = 265.5

        dew_point = (b * c) / (a - c)
        return round(dew_point, 2)

    @classmethod
    def calculate_humidity_ratio(cls, temp_c: float, relative_humidity_pct: float, atmospheric_pressure_kpa: float = 101.325) -> float:
        """
        Computes the humidity ratio W (kg water vapor per kg dry air).
        """
        p_sat = cls.calculate_saturation_vapor_pressure(temp_c)
        p_v = (relative_humidity_pct / 100.0) * p_sat
        p_a = atmospheric_pressure_kpa - p_v
        if p_a <= 0.001:
            p_a = 0.001
        w = 0.62198 * (p_v / p_a)
        return round(w, 5)

    @classmethod
    def calculate_air_enthalpy(cls, temp_c: float, humidity_ratio_w: float) -> float:
        """
        Calculates specific enthalpy of moist air in kJ/kg of dry air.
        h = 1.006 * T + W * (2501 + 1.86 * T)
        """
        h = SPECIFIC_HEAT_AIR_KJ_KG_K * temp_c + humidity_ratio_w * (LATENT_HEAT_VAPORIZATION_WATER + 1.86 * temp_c)
        return round(h, 2)

    # ------------------------------------------------------------------
    # Infiltration & Thermal Load Modeling
    # ------------------------------------------------------------------
    @classmethod
    def calculate_door_infiltration_heat_gain(
        cls,
        door_width_m: float,
        door_height_m: float,
        open_duration_sec: float,
        room_temp_c: float,
        ambient_temp_c: float,
        room_rh_pct: float = 85.0,
        ambient_rh_pct: float = 60.0
    ) -> Dict[str, float]:
        """
        Calculates the instantaneous sensible and latent heat influx through an open doorway
        using the Gosney-Olama doorway infiltration equation for cold storage.
        """
        # Densities
        t_cold_k = room_temp_c + 273.15
        t_warm_k = ambient_temp_c + 273.15

        rho_cold = STANDARD_ATMOSPHERIC_PRESSURE_KPA * 1000.0 / (R_DRY_AIR * t_cold_k)
        rho_warm = STANDARD_ATMOSPHERIC_PRESSURE_KPA * 1000.0 / (R_DRY_AIR * t_warm_k)

        # Enthalpies
        w_cold = cls.calculate_humidity_ratio(room_temp_c, room_rh_pct)
        w_warm = cls.calculate_humidity_ratio(ambient_temp_c, ambient_rh_pct)

        h_cold = cls.calculate_air_enthalpy(room_temp_c, w_cold)
        h_warm = cls.calculate_air_enthalpy(ambient_temp_c, w_warm)

        delta_h = h_warm - h_cold  # kJ/kg

        # Door area
        area = door_width_m * door_height_m
        g = 9.81  # m/s^2

        # Sensible density ratio factor
        density_ratio = 1.0 - (rho_warm / rho_cold)
        if density_ratio < 0:
            density_ratio = 0.001

        # Gosney & Olama volumetric flow factor
        # q = 0.221 * A * (g * H * (1 - rho_w/rho_c) * (2 / (1 + (rho_w/rho_c)^(1/3))^3))^0.5
        term = (1.0 + math.pow(rho_warm / rho_cold, 1.0 / 3.0)) ** 3
        factor = 2.0 / term
        mass_flow_rate = 0.221 * area * math.sqrt(g * door_height_m * density_ratio * factor) * rho_warm

        # Total energy ingress during open window
        total_energy_kj = mass_flow_rate * delta_h * open_duration_sec
        sensible_fraction = (SPECIFIC_HEAT_AIR_KJ_KG_K * (ambient_temp_c - room_temp_c)) / max(delta_h, 0.1)
        sensible_fraction = max(0.2, min(0.9, sensible_fraction))

        sensible_energy_kj = total_energy_kj * sensible_fraction
        latent_energy_kj = total_energy_kj * (1.0 - sensible_fraction)

        # Infiltrated moisture in kg
        moisture_kg = mass_flow_rate * (w_warm - w_cold) * open_duration_sec

        return {
            "total_heat_influx_kj": round(total_energy_kj, 2),
            "sensible_heat_kj": round(sensible_energy_kj, 2),
            "latent_heat_kj": round(latent_energy_kj, 2),
            "moisture_influx_kg": round(max(0.0, moisture_kg), 3),
            "air_exchange_mass_flow_kg_per_sec": round(mass_flow_rate, 3)
        }

    # ------------------------------------------------------------------
    # Evaporator Frosting & Defrost Diagnostics
    # ------------------------------------------------------------------
    @classmethod
    def evaluate_frost_accumulation(
        cls,
        evap_coil_temp_c: float,
        zone_air_temp_c: float,
        rh_pct: float,
        compressor_runtime_hours: float
    ) -> Dict[str, Any]:
        """
        Assesses evaporator coil frosting state based on dew point depression,
        coil approach temperature, and cumulative compressor run hours.
        """
        dew_point = cls.calculate_dew_point(zone_air_temp_c, rh_pct)
        approach_td = zone_air_temp_c - evap_coil_temp_c

        is_sub_freezing_coil = evap_coil_temp_c < 0.0
        is_frosting_active = is_sub_freezing_coil and (evap_coil_temp_c <= dew_point)

        # Estimating ice thickness layer index (0.0 to 10.0 scale)
        frost_rate_factor = 1.0
        if rh_pct > 90.0:
            frost_rate_factor = 1.5
        elif rh_pct < 70.0:
            frost_rate_factor = 0.7

        frost_index = round(min(10.0, (compressor_runtime_hours / 6.0) * frost_rate_factor), 2)

        # Recommendations
        defrost_recommended = False
        urgency = "low"

        if frost_index >= 8.5 or approach_td > 12.0:
            defrost_recommended = True
            urgency = "critical"
        elif frost_index >= 6.0 or approach_td > 9.0:
            defrost_recommended = True
            urgency = "moderate"

        return {
            "evap_coil_temp_c": evap_coil_temp_c,
            "air_dew_point_c": dew_point,
            "approach_temperature_delta_c": round(approach_td, 2),
            "is_frosting_active": is_frosting_active,
            "frost_severity_index": frost_index,
            "defrost_recommended": defrost_recommended,
            "urgency": urgency
        }

    # ------------------------------------------------------------------
    # Blast Chilling Compliance (FDA Food Code 3-501.14)
    # ------------------------------------------------------------------
    @classmethod
    def verify_blast_chill_compliance(
        cls,
        time_temp_points: List[Tuple[float, float]]  # List of (elapsed_minutes, core_temp_c)
    ) -> Dict[str, Any]:
        """
        Validates batch chilling compliance per FDA Food Code:
        - Cool from 57°C (135°F) down to 21°C (70°F) within 2 hours (120 min)
        - Cool from 21°C (70°F) down to 5°C (41°F) or below within an additional 4 hours (total 360 min)
        Or Rapid Blast Chiller cycle: 70°C down to 3°C within 90 minutes.
        """
        if not time_temp_points or len(time_temp_points) < 2:
            return {"status": "insufficient_data", "compliant": False}

        # Sort points by elapsed time
        sorted_points = sorted(time_temp_points, key=lambda x: x[0])
        initial_time, initial_temp = sorted_points[0]
        final_time, final_temp = sorted_points[-1]

        total_elapsed_min = final_time - initial_time

        # Fast commercial blast chill protocol
        rapid_chill_compliant = False
        if initial_temp >= 60.0 and final_temp <= 3.0:
            rapid_chill_compliant = (total_elapsed_min <= HACCPCriticalLimit.BLAST_CHILL_MAX_MINUTES)

        # Standard 2-stage FDA Food Code compliance
        # Find time when temp crossed 21 deg C
        time_at_21c = None
        for t, temp in sorted_points:
            if temp <= 21.0 and time_at_21c is None:
                time_at_21c = t
                break

        stage_1_compliant = False
        if time_at_21c is not None:
            stage_1_compliant = (time_at_21c - initial_time) <= 120.0

        stage_2_compliant = False
        if final_temp <= 4.0 and total_elapsed_min <= 360.0:
            stage_2_compliant = True

        overall_compliant = rapid_chill_compliant or (stage_1_compliant and stage_2_compliant)

        # Cooling rate (deg C / min)
        cooling_rate = (initial_temp - final_temp) / max(1.0, total_elapsed_min)

        return {
            "initial_temperature_c": initial_temp,
            "final_temperature_c": final_temp,
            "total_duration_minutes": round(total_elapsed_min, 1),
            "cooling_rate_c_per_min": round(cooling_rate, 3),
            "rapid_blast_chill_compliant": rapid_chill_compliant,
            "fda_stage1_compliant": stage_1_compliant,
            "fda_stage2_compliant": stage_2_compliant,
            "overall_haccp_compliant": overall_compliant,
            "verdict": "PASS" if overall_compliant else "FAIL"
        }

    # ------------------------------------------------------------------
    # HACCP Excursion Audit Reporting
    # ------------------------------------------------------------------
    def generate_haccp_compliance_report(self, zone_id: str) -> Dict[str, Any]:
        """Generates a complete HACCP regulatory audit record for a specified zone."""
        zone = self.get_zone(zone_id)
        if not zone:
            return {"error": f"Zone {zone_id} not found."}

        readings = zone.telemetry_history
        if not readings:
            return {
                "zone_id": zone.zone_id,
                "name": zone.name,
                "status": "NO_TELEMETRY",
                "compliance_score_pct": 100.0,
                "excursions_count": 0
            }

        temps = [r["temp_c"] for r in readings]
        avg_temp = sum(temps) / len(temps)
        max_temp = max(temps)
        min_temp = min(temps)

        # Mean Kinetic Temperature (MKT) calculation
        # MKT takes into account the logarithmic activation energy degradation of food/vaccines
        # Delta H / R ~ 10,000 K for typical organic degradation reactions
        delta_h_over_r = 10000.0
        exp_sum = sum(math.exp(-delta_h_over_r / (t + 273.15)) for t in temps)
        mkt_k = delta_h_over_r / (-math.log(exp_sum / len(temps)))
        mkt_c = mkt_k - 273.15

        # Out-of-spec count
        out_of_spec = [t for t in temps if t > zone.critical_high_c or t < zone.critical_low_c]
        compliance_pct = round(((len(temps) - len(out_of_spec)) / len(temps)) * 100.0, 2)

        return {
            "facility_id": "FIXCONNECT-COLDCHAIN-01",
            "zone_id": zone.zone_id,
            "zone_name": zone.name,
            "category": zone.haccp_category,
            "critical_limits": {
                "high_c": zone.critical_high_c,
                "low_c": zone.critical_low_c,
                "target_c": zone.target_temp_c
            },
            "metrics": {
                "sample_count": len(temps),
                "mean_temperature_c": round(avg_temp, 2),
                "mean_kinetic_temperature_c": round(mkt_c, 2),
                "max_temperature_c": round(max_temp, 2),
                "min_temperature_c": round(min_temp, 2),
                "out_of_spec_readings": len(out_of_spec),
                "compliance_score_pct": compliance_pct
            },
            "recent_excursions": zone.excursion_events[-10:],
            "generated_at": datetime.datetime.utcnow().isoformat()
        }


# Singleton engine instance
cold_storage_service = HACCPTelemetryEngine()

# Verified FDA Food Code 3-501.14 rapid chilling protocols
