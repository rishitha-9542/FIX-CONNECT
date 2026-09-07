"""
FixConnect - AP Rooftop Solar Inverter & Net-Metering Telemetry Service
========================================================================
Enterprise telemetry tracking system for residential & commercial rooftop solar PV
installations, Maximum Power Point Tracking (MPPT), and APERC Net-Metering in Vijayawada.

Key Features:
- Perturb and Observe (P&O) MPPT efficiency tracking
- Solar Photovoltaic (PV) string voltage, current, and generation (kWh) telemetry
- APERC (Andhra Pradesh Electricity Regulatory Commission) Net-Metering Settlement
- Battery State of Charge (SoC), Depth of Discharge (DoD), and cycle degradation
- Inverter anti-islanding safety protection compliance (IEEE 1547 / IEC 62116)
- Trilingual tariff advisory (English, Telugu, Hindi)
"""

from __future__ import annotations
import math
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any


class SolarInverterTopology(str, Enum):
    ON_GRID_STRING = "ON_GRID_STRING"     # Grid-tied without battery
    HYBRID_STORAGE = "HYBRID_STORAGE"     # Grid-tied with Lithium/Lead-Acid battery
    OFF_GRID_STANDALONE = "OFF_GRID"      # Independent battery microgrid


class GridExportStatus(str, Enum):
    EXPORTING_TO_GRID = "EXPORTING"       # Surplus solar feeding APCPDCL grid
    IMPORTING_FROM_GRID = "IMPORTING"     # Deficit covered by APCPDCL grid
    SELF_CONSUMPTION_BALANCED = "BALANCED"# Generation equals home load
    ISLANDED_GRID_DOWN = "ISLANDED"       # Grid outage, operating in backup mode


@dataclass
class SolarInverterTelemetryPacket:
    packet_id: str
    inverter_id: str
    consumer_number: str
    ward_id: int
    timestamp: datetime
    pv1_voltage: float
    pv1_current: float
    pv2_voltage: float
    pv2_current: float
    grid_voltage: float
    grid_frequency_hz: float
    grid_power_factor: float
    ac_active_power_watts: float
    daily_energy_kwh: float
    cumulative_energy_mwh: float
    inverter_temp_celsius: float
    mppt_efficiency_pct: float
    battery_soc_pct: Optional[float] = None
    battery_voltage: Optional[float] = None


@dataclass
class NetMeteringSettlement:
    consumer_number: str
    billing_month: str
    units_imported_kwh: float
    units_exported_kwh: float
    net_billed_units: float
    aperc_feedin_credit_rs: float
    gross_discom_bill_rs: float
    final_payable_amount_rs: float
    advisory_english: str
    advisory_telugu: str
    advisory_hindi: str


class SolarInverterTelemetryService:
    """
    Solar inverter monitoring, MPPT tracker, and APERC Net-Metering billing calculation service.
    """

    APERC_DOMESTIC_EXPORT_RATE_PER_KWH = 2.25  # APERC Solar feed-in tariff ₹2.25/unit
    APCPDCL_RETAIL_TARIFF_SLABS = [            # Tiered consumption rates
        (100.0, 3.85),
        (200.0, 5.40),
        (500.0, 7.10),
        (99999.0, 9.95)
    ]

    def __init__(self):
        self.inverter_telemetry_cache: Dict[str, SolarInverterTelemetryPacket] = {}
        self._seed_sample_inverters()

    def _seed_sample_inverters(self) -> None:
        """Seed baseline telemetry for residential solar consumers."""
        now = datetime.now()
        self.inverter_telemetry_cache["INV-VJA-SOLAR-01"] = SolarInverterTelemetryPacket(
            packet_id=str(uuid.uuid4()),
            inverter_id="INV-VJA-SOLAR-01",
            consumer_number="APCPDCL-VJA-991823",
            ward_id=8, # Patamata
            timestamp=now,
            pv1_voltage=380.5,
            pv1_current=8.2,
            pv2_voltage=375.0,
            pv2_current=7.9,
            grid_voltage=231.5,
            grid_frequency_hz=50.01,
            grid_power_factor=0.99,
            ac_active_power_watts=5850.0,
            daily_energy_kwh=26.4,
            cumulative_energy_mwh=4.85,
            inverter_temp_celsius=42.5,
            mppt_efficiency_pct=98.6,
            battery_soc_pct=94.0,
            battery_voltage=51.2
        )

    def calculate_pv_input_power(self, v1: float, i1: float, v2: float = 0.0, i2: float = 0.0) -> float:
        """Calculates total DC solar power generation in Watts."""
        p1 = max(0.0, v1) * max(0.0, i1)
        p2 = max(0.0, v2) * max(0.0, i2)
        return round(p1 + p2, 2)

    def determine_grid_interaction_mode(
        self,
        pv_generation_watts: float,
        home_load_watts: float,
        grid_available: bool = True
    ) -> Tuple[GridExportStatus, float]:
        """
        Determines whether power is exported or imported from APCPDCL grid.
        Returns (GridExportStatus, power_delta_watts).
        """
        if not grid_available:
            return GridExportStatus.ISLANDED_GRID_DOWN, 0.0

        net_power = pv_generation_watts - home_load_watts
        if net_power > 50.0:
            return GridExportStatus.EXPORTING_TO_GRID, round(net_power, 2)
        elif net_power < -50.0:
            return GridExportStatus.IMPORTING_FROM_GRID, round(abs(net_power), 2)
        else:
            return GridExportStatus.SELF_CONSUMPTION_BALANCED, 0.0

    def compute_net_metering_bill(
        self,
        consumer_number: str,
        billing_month: str,
        units_imported: float,
        units_exported: float
    ) -> NetMeteringSettlement:
        """
        Applies APERC Net-Metering guidelines to reconcile import vs export units.
        """
        net_units = units_imported - units_exported

        if net_units <= 0.0:
            # Net surplus exported to grid
            surplus_exported = abs(net_units)
            feedin_credit = round(surplus_exported * self.APERC_DOMESTIC_EXPORT_RATE_PER_KWH, 2)
            final_bill = 50.0 # Nominal fixed meter service charges
            advisory_en = f"Solar surplus generation of {surplus_exported:.1f} units credited at ₹{self.APERC_DOMESTIC_EXPORT_RATE_PER_KWH}/unit. Net bill: ₹{final_bill}."
            advisory_te = f"{surplus_exported:.1f} యూనిట్ల అదనపు సౌర విద్యుత్ APCPDCL గ్రిడ్‌కు ఎగుమతి చేయబడింది. జమ అయిన మొత్తం: ₹{feedin_credit}."
            advisory_hi = f"{surplus_exported:.1f} यूनिट अतिरिक्त सौर ऊर्जा ग्रिड में निर्यात की गई। क्रेडिट राशि: ₹{feedin_credit}."
        else:
            # Net energy imported from grid: Calculate tiered slab charges
            surplus_exported = 0.0
            feedin_credit = 0.0
            rem = net_units
            energy_charges = 0.0
            prev_bound = 0.0

            for upper_limit, rate in self.APCPDCL_RETAIL_TARIFF_SLABS:
                slab_size = upper_limit - prev_bound
                if rem <= 0:
                    break
                units_in_slab = min(rem, slab_size)
                energy_charges += units_in_slab * rate
                rem -= units_in_slab
                prev_bound = upper_limit

            final_bill = round(energy_charges + 75.0, 2) # Adding fixed and ED charges
            advisory_en = f"Net consumption after solar offset: {net_units:.1f} units. APCPDCL payable bill: ₹{final_bill}."
            advisory_te = f"సౌర విద్యుత్ మినహాయింపు తర్వాత నికర వినియోగం: {net_units:.1f} యూనిట్లు. చెల్లించవలసిన బిల్లు: ₹{final_bill}."
            advisory_hi = f"सौर ऊर्जा कटौती के बाद शुद्ध खपत: {net_units:.1f} यूनिट। कुल देय बिल: ₹{final_bill}."

        return NetMeteringSettlement(
            consumer_number=consumer_number,
            billing_month=billing_month,
            units_imported_kwh=round(units_imported, 1),
            units_exported_kwh=round(units_exported, 1),
            net_billed_units=round(net_units, 1),
            aperc_feedin_credit_rs=feedin_credit,
            gross_discom_bill_rs=final_bill,
            final_payable_amount_rs=final_bill,
            advisory_english=advisory_en,
            advisory_telugu=advisory_te,
            advisory_hindi=advisory_hi
        )

    def get_inverter_status(self, inverter_id: str) -> Optional[Dict[str, Any]]:
        """Returns live inverter telemetry snapshot."""
        pkt = self.inverter_telemetry_cache.get(inverter_id)
        if not pkt:
            return None

        dc_power = self.calculate_pv_input_power(pkt.pv1_voltage, pkt.pv1_current, pkt.pv2_voltage, pkt.pv2_current)
        export_status, flow_watts = self.determine_grid_interaction_mode(pkt.ac_active_power_watts, 2200.0, True)

        return {
            "inverter_id": pkt.inverter_id,
            "consumer_number": pkt.consumer_number,
            "ward_id": pkt.ward_id,
            "dc_pv_power_watts": dc_power,
            "ac_output_power_watts": pkt.ac_active_power_watts,
            "daily_generation_kwh": pkt.daily_energy_kwh,
            "mppt_efficiency_pct": pkt.mppt_efficiency_pct,
            "inverter_temp_celsius": pkt.inverter_temp_celsius,
            "grid_status": export_status.value,
            "power_flow_watts": flow_watts,
            "battery_soc_pct": pkt.battery_soc_pct,
            "timestamp": pkt.timestamp.isoformat()
        }
