"""
FixConnect - APCPDCL Substation Grid Telemetry & Feeder Telemetry Service
==========================================================================
Enterprise telemetry tracking system interfacing with Andhra Pradesh Central
Power Distribution Corporation Limited (APCPDCL) 33/11kV substations, distribution
transformers (DTRs), and feeder circuits across Vijayawada Municipal Corporation (VMC).

Monitors nominal voltage (230V single phase / 415V three phase), harmonic distortion,
voltage sags/swells, and power outages. Protects sensitive appliance inverters, compressors,
and automatically reschedules home visits when feeder corridors suffer blackouts.
"""

from __future__ import annotations
import math
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any


class GridPhaseType(str, Enum):
    SINGLE_PHASE = "SINGLE_PHASE_230V"
    THREE_PHASE = "THREE_PHASE_415V"


class FeederVoltageStatus(str, Enum):
    OPTIMAL = "OPTIMAL"                  # 215V - 245V
    MILD_SAG = "MILD_SAG"                # 195V - 214V
    SEVERE_SAG = "SEVERE_SAG"            # 160V - 194V (Compressor stall risk)
    BROWNOUT = "BROWNOUT"                # < 160V (Immediate shutdown recommended)
    MILD_SWELL = "MILD_SWELL"            # 246V - 260V
    SEVERE_SURGE = "SEVERE_SURGE"        # > 260V (Varistor / PCB damage risk)
    TOTAL_OUTAGE = "TOTAL_OUTAGE"        # 0V (Feeder trip / APCPDCL load shedding)


class ApplianceProtectionAction(str, Enum):
    NORMAL_OPERATION = "NORMAL_OPERATION"
    ENABLE_COMPRESSOR_DELAY = "ENABLE_COMPRESSOR_DELAY"
    ENGAGE_VOLTAGE_STABILIZER = "ENGAGE_VOLTAGE_STABILIZER"
    SAFE_SHUTDOWN_RECOMMENDED = "SAFE_SHUTDOWN_RECOMMENDED"
    ISOLATE_MAINS_IMMEDIATE = "ISOLATE_MAINS_IMMEDIATE"
    POSTPONE_SERVICE_VISIT = "POSTPONE_SERVICE_VISIT"


@dataclass
class FeederMeasurement:
    measurement_id: str
    feeder_id: str
    substation_id: str
    timestamp: datetime
    voltage_r: float
    voltage_y: float
    voltage_b: float
    frequency_hz: float
    current_amperes: float
    power_factor: float
    active_power_kw: float
    thd_voltage_pct: float
    is_breaker_closed: bool

    @property
    def avg_phase_voltage(self) -> float:
        return (self.voltage_r + self.voltage_y + self.voltage_b) / 3.0


@dataclass
class SubstationNode:
    substation_id: str
    name: str
    division: str
    latitude: float
    longitude: float
    capacity_mva: float
    incomer_voltage_kv: float
    feeders: List[str] = field(default_factory=list)
    ward_coverage: List[int] = field(default_factory=list)


@dataclass
class GridIncidentAlert:
    alert_id: str
    feeder_id: str
    substation_id: str
    ward_id: int
    incident_type: FeederVoltageStatus
    recommended_action: ApplianceProtectionAction
    detected_at: datetime
    affected_customers_count: int
    estimated_restoration_minutes: int
    advisory_telugu: str
    advisory_hindi: str
    advisory_english: str


class SubstationGridTelemetryService:
    """
    Substation telemetry processor, voltage health index calculator,
    and appliance power-surge protection engine for APCPDCL Vijayawada circles.
    """

    NOMINAL_SINGLE_PHASE = 230.0
    NOMINAL_THREE_PHASE = 415.0
    NOMINAL_FREQUENCY = 50.0

    # APCPDCL Vijayawada 33/11kV Substation Directory
    SUBSTATIONS_CATALOG: Dict[str, SubstationNode] = {
        "SS-VJA-GUNADALA": SubstationNode(
            substation_id="SS-VJA-GUNADALA",
            name="Gunadala 33/11kV Substation",
            division="Vijayawada North",
            latitude=16.5162,
            longitude=80.6625,
            capacity_mva=16.0,
            incomer_voltage_kv=33.0,
            feeders=["FDR-GUN-01-MARYMATHA", "FDR-GUN-02-RINGROAD", "FDR-GUN-03-RAMAVARAPPADU"],
            ward_coverage=[14, 15, 16, 17]
        ),
        "SS-VJA-BHAVANIPURAM": SubstationNode(
            substation_id="SS-VJA-BHAVANIPURAM",
            name="Bhavanipuram 33/11kV Substation",
            division="Vijayawada West",
            latitude=16.5284,
            longitude=80.6019,
            capacity_mva=20.0,
            incomer_voltage_kv=33.0,
            feeders=["FDR-BHP-01-RIVERVIEW", "FDR-BHP-02-SWATHI", "FDR-BHP-03-KUMMARIPALEM"],
            ward_coverage=[29, 30, 31, 32]
        ),
        "SS-VJA-AUTONAGAR": SubstationNode(
            substation_id="SS-VJA-AUTONAGAR",
            name="Auto Nagar Industrial 33/11kV Substation",
            division="Vijayawada East",
            latitude=16.4950,
            longitude=80.6800,
            capacity_mva=25.0,
            incomer_voltage_kv=33.0,
            feeders=["FDR-ATN-01-GATE1", "FDR-ATN-02-KANURU", "FDR-ATN-03-CENTRALDEPOT"],
            ward_coverage=[10, 11, 12, 13]
        ),
        "SS-VJA-GOVERNORPET": SubstationNode(
            substation_id="SS-VJA-GOVERNORPET",
            name="Governorpet 33/11kV Substation",
            division="Vijayawada Central",
            latitude=16.5125,
            longitude=80.6278,
            capacity_mva=16.0,
            incomer_voltage_kv=33.0,
            feeders=["FDR-GVP-01-ELURUROAD", "FDR-GVP-02-MGM", "FDR-GVP-03-BESANTPARK"],
            ward_coverage=[22, 23, 24, 25]
        ),
        "SS-VJA-BENZCIRCLE": SubstationNode(
            substation_id="SS-VJA-BENZCIRCLE",
            name="Benz Circle Commercial 33/11kV Substation",
            division="Vijayawada Central",
            latitude=16.4988,
            longitude=80.6514,
            capacity_mva=20.0,
            incomer_voltage_kv=33.0,
            feeders=["FDR-BNC-01-BANDARROAD", "FDR-BNC-02-PATAMATA", "FDR-BNC-03-PINAMANI"],
            ward_coverage=[7, 8, 9, 18]
        ),
        "SS-VJA-ONETOWN": SubstationNode(
            substation_id="SS-VJA-ONETOWN",
            name="One Town Heritage 33/11kV Substation",
            division="Vijayawada West",
            latitude=16.5181,
            longitude=80.6122,
            capacity_mva=12.5,
            incomer_voltage_kv=33.0,
            feeders=["FDR-ONT-01-KANAKADURGA", "FDR-ONT-02-KALESWARARAO", "FDR-ONT-03-BRAHMANASTREET"],
            ward_coverage=[26, 27, 28, 33]
        )
    }

    def __init__(self):
        self.feeder_telemetry_cache: Dict[str, FeederMeasurement] = {}
        self.active_incidents: Dict[str, GridIncidentAlert] = {}
        self._initialize_baseline_telemetry()

    def _initialize_baseline_telemetry(self) -> None:
        """Seed baseline normal operation measurements for all registered feeders."""
        now = datetime.now()
        for ss_id, ss in self.SUBSTATIONS_CATALOG.items():
            for fdr_id in ss.feeders:
                meas = FeederMeasurement(
                    measurement_id=str(uuid.uuid4()),
                    feeder_id=fdr_id,
                    substation_id=ss_id,
                    timestamp=now,
                    voltage_r=231.2,
                    voltage_y=230.8,
                    voltage_b=229.5,
                    frequency_hz=50.02,
                    current_amperes=180.4,
                    power_factor=0.96,
                    active_power_kw=120.5,
                    thd_voltage_pct=2.1,
                    is_breaker_closed=True
                )
                self.feeder_telemetry_cache[fdr_id] = meas

    def evaluate_voltage_status(self, voltage: float, is_breaker_closed: bool = True) -> FeederVoltageStatus:
        """
        Classifies instantaneous voltage into standard APCPDCL quality bands.
        """
        if not is_breaker_closed or voltage < 20.0:
            return FeederVoltageStatus.TOTAL_OUTAGE
        elif voltage < 160.0:
            return FeederVoltageStatus.BROWNOUT
        elif voltage < 195.0:
            return FeederVoltageStatus.SEVERE_SAG
        elif voltage < 215.0:
            return FeederVoltageStatus.MILD_SAG
        elif voltage <= 245.0:
            return FeederVoltageStatus.OPTIMAL
        elif voltage <= 260.0:
            return FeederVoltageStatus.MILD_SWELL
        else:
            return FeederVoltageStatus.SEVERE_SURGE

    def determine_appliance_action(
        self,
        status: FeederVoltageStatus,
        appliance_category: str
    ) -> ApplianceProtectionAction:
        """
        Calculates protective action for specific appliance type under grid conditions.
        """
        cat = appliance_category.lower()
        is_motor_driven = any(m in cat for m in ["ac", "air_conditioner", "refrigerator", "washing_machine", "pump"])

        if status == FeederVoltageStatus.TOTAL_OUTAGE:
            return ApplianceProtectionAction.POSTPONE_SERVICE_VISIT
        elif status == FeederVoltageStatus.SEVERE_SURGE:
            return ApplianceProtectionAction.ISOLATE_MAINS_IMMEDIATE
        elif status == FeederVoltageStatus.BROWNOUT:
            return ApplianceProtectionAction.SAFE_SHUTDOWN_RECOMMENDED
        elif status == FeederVoltageStatus.SEVERE_SAG:
            if is_motor_driven:
                return ApplianceProtectionAction.ENABLE_COMPRESSOR_DELAY
            return ApplianceProtectionAction.ENGAGE_VOLTAGE_STABILIZER
        elif status == FeederVoltageStatus.MILD_SWELL or status == FeederVoltageStatus.MILD_SAG:
            return ApplianceProtectionAction.ENGAGE_VOLTAGE_STABILIZER
        return ApplianceProtectionAction.NORMAL_OPERATION

    def ingest_telemetry_packet(
        self,
        feeder_id: str,
        voltage_r: float,
        voltage_y: float,
        voltage_b: float,
        current_amperes: float,
        frequency_hz: float = 50.0,
        power_factor: float = 0.95,
        thd_pct: float = 2.0,
        is_breaker_closed: bool = True,
        timestamp: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Processes real-time telemetry packet from APCPDCL SCADA / RTU modem.
        """
        substation_id = ""
        for ss in self.SUBSTATIONS_CATALOG.values():
            if feeder_id in ss.feeders:
                substation_id = ss.substation_id
                break

        if not substation_id:
            substation_id = "SS-VJA-GENERIC"

        ts = timestamp or datetime.now()
        measurement = FeederMeasurement(
            measurement_id=str(uuid.uuid4()),
            feeder_id=feeder_id,
            substation_id=substation_id,
            timestamp=ts,
            voltage_r=voltage_r,
            voltage_y=voltage_y,
            voltage_b=voltage_b,
            frequency_hz=frequency_hz,
            current_amperes=current_amperes,
            power_factor=power_factor,
            active_power_kw=(voltage_r * current_amperes * power_factor) / 1000.0,
            thd_voltage_pct=thd_pct,
            is_breaker_closed=is_breaker_closed
        )

        self.feeder_telemetry_cache[feeder_id] = measurement
        avg_v = measurement.avg_phase_voltage
        voltage_status = self.evaluate_voltage_status(avg_v, is_breaker_closed)

        incident_created = False
        incident_id = None

        if voltage_status in [FeederVoltageStatus.TOTAL_OUTAGE, FeederVoltageStatus.SEVERE_SURGE, FeederVoltageStatus.BROWNOUT]:
            alert = self._generate_incident_alert(measurement, voltage_status)
            self.active_incidents[feeder_id] = alert
            incident_created = True
            incident_id = alert.alert_id
        elif feeder_id in self.active_incidents and voltage_status == FeederVoltageStatus.OPTIMAL:
            del self.active_incidents[feeder_id]

        return {
            "measurement_id": measurement.measurement_id,
            "feeder_id": feeder_id,
            "substation_id": substation_id,
            "avg_voltage": round(avg_v, 2),
            "status": voltage_status.value,
            "incident_flag": incident_created,
            "incident_id": incident_id,
            "timestamp": ts.isoformat()
        }

    def _generate_incident_alert(
        self,
        meas: FeederMeasurement,
        status: FeederVoltageStatus
    ) -> GridIncidentAlert:
        """
        Constructs a localized trilingual advisory for grid power deviations.
        """
        ss = self.SUBSTATIONS_CATALOG.get(meas.substation_id)
        ward_id = ss.ward_coverage[0] if ss and ss.ward_coverage else 1
        alert_id = f"ALERT-{meas.feeder_id}-{int(datetime.now().timestamp())}"

        if status == FeederVoltageStatus.TOTAL_OUTAGE:
            action = ApplianceProtectionAction.POSTPONE_SERVICE_VISIT
            est_mins = 90
            en = f"APCPDCL Feeder {meas.feeder_id} is down. Grid power outage detected. Technician visits will be paused."
            te = f"APCPDCL ఫీడర్ {meas.feeder_id} పనిచేయడం లేదు. విద్యుత్ సరఫరా నిలిచిపోయింది. సర్వీస్ విజిట్ ఆలస్యం కావచ్చు."
            hi = f"APCPDCL फीडर {meas.feeder_id} बंद है। बिजली आपूर्ति बाधित है। तकनीशियन का दौरा स्थगित किया जा सकता है।"
        elif status == FeederVoltageStatus.SEVERE_SURGE:
            action = ApplianceProtectionAction.ISOLATE_MAINS_IMMEDIATE
            est_mins = 45
            en = f"Severe voltage surge ({meas.avg_phase_voltage:.1f}V) on {meas.feeder_id}. Unplug appliances immediately to avoid PCB damage."
            te = f"ఫీడర్ {meas.feeder_id} లో అధిక వోల్టేజ్ ({meas.avg_phase_voltage:.1f}V) ఉంది. గృహోపకరణాలను వెంటనే ప్లగ్ నుండి తొలగించండి."
            hi = f"फीडर {meas.feeder_id} पर अत्यधिक वोल्टेज ({meas.avg_phase_voltage:.1f}V) दर्ज किया गया है। तुरंत उपकरण अनप्लग करें।"
        else:
            action = ApplianceProtectionAction.SAFE_SHUTDOWN_RECOMMENDED
            est_mins = 60
            en = f"Severe voltage brownout ({meas.avg_phase_voltage:.1f}V) on {meas.feeder_id}. Compressor motors must be turned off."
            te = f"ఫీడర్ {meas.feeder_id} లో తీవ్రమైన వోల్టేజ్ తగ్గుదల ({meas.avg_phase_voltage:.1f}V) ఉంది. కంప్రెసర్ మోటార్లను ఆపండి."
            hi = f"फीडर {meas.feeder_id} पर अत्यधिक कम वोल्टेज ({meas.avg_phase_voltage:.1f}V) है। कंप्रेसर मोटर बंद करें।"

        return GridIncidentAlert(
            alert_id=alert_id,
            feeder_id=meas.feeder_id,
            substation_id=meas.substation_id,
            ward_id=ward_id,
            incident_type=status,
            recommended_action=action,
            detected_at=meas.timestamp,
            affected_customers_count=120,
            estimated_restoration_minutes=est_mins,
            advisory_telugu=te,
            advisory_hindi=hi,
            advisory_english=en
        )

    def get_feeder_status(self, feeder_id: str) -> Optional[Dict[str, Any]]:
        """Returns the latest telemetry packet and status for a specific feeder."""
        meas = self.feeder_telemetry_cache.get(feeder_id)
        if not meas:
            return None

        status = self.evaluate_voltage_status(meas.avg_phase_voltage, meas.is_breaker_closed)
        alert = self.active_incidents.get(feeder_id)

        return {
            "feeder_id": meas.feeder_id,
            "substation_id": meas.substation_id,
            "avg_voltage": round(meas.avg_phase_voltage, 2),
            "voltage_r": round(meas.voltage_r, 2),
            "voltage_y": round(meas.voltage_y, 2),
            "voltage_b": round(meas.voltage_b, 2),
            "frequency_hz": round(meas.frequency_hz, 2),
            "current_amperes": round(meas.current_amperes, 2),
            "power_factor": round(meas.power_factor, 2),
            "thd_pct": round(meas.thd_voltage_pct, 2),
            "is_breaker_closed": meas.is_breaker_closed,
            "status": status.value,
            "has_active_incident": alert is not None,
            "incident": {
                "alert_id": alert.alert_id,
                "type": alert.incident_type.value,
                "action": alert.recommended_action.value,
                "estimated_restoration_mins": alert.estimated_restoration_minutes,
                "advisory": alert.advisory_english
            } if alert else None,
            "timestamp": meas.timestamp.isoformat()
        }

    def get_ward_grid_health(self, ward_id: int) -> Dict[str, Any]:
        """
        Returns grid reliability metrics for a Vijayawada municipal ward.
        """
        matched_feeders: List[str] = []
        for ss in self.SUBSTATIONS_CATALOG.values():
            if ward_id in ss.ward_coverage:
                matched_feeders.extend(ss.feeders)

        if not matched_feeders:
            matched_feeders = ["FDR-BNC-01-BANDARROAD"]

        voltages = []
        incidents = 0
        for fdr in matched_feeders:
            meas = self.feeder_telemetry_cache.get(fdr)
            if meas:
                voltages.append(meas.avg_phase_voltage)
            if fdr in self.active_incidents:
                incidents += 1

        avg_ward_v = sum(voltages) / len(voltages) if voltages else 230.0
        health_score = max(0.0, min(100.0, 100.0 - (incidents * 35.0) - abs(avg_ward_v - 230.0) * 1.5))

        return {
            "ward_id": ward_id,
            "associated_feeders": matched_feeders,
            "average_voltage": round(avg_ward_v, 2),
            "active_incidents_count": incidents,
            "grid_health_score_pct": round(health_score, 1),
            "safe_for_testing": incidents == 0 and 205.0 <= avg_ward_v <= 250.0
        }

    def list_all_substations(self) -> List[Dict[str, Any]]:
        """Returns catalogue of all 33/11kV substations with live status."""
        results = []
        for ss in self.SUBSTATIONS_CATALOG.values():
            active_fdr_count = len(ss.feeders)
            fault_count = sum(1 for f in ss.feeders if f in self.active_incidents)
            results.append({
                "substation_id": ss.substation_id,
                "name": ss.name,
                "division": ss.division,
                "capacity_mva": ss.capacity_mva,
                "incomer_voltage_kv": ss.incomer_voltage_kv,
                "feeders_count": active_fdr_count,
                "faulty_feeders_count": fault_count,
                "coordinates": {"lat": ss.latitude, "lng": ss.longitude},
                "ward_coverage": ss.ward_coverage,
                "status": "DEGRADED" if fault_count > 0 else "NORMAL"
            })
        return results
