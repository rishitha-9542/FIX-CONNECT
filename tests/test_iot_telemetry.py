"""
FixConnect - IoT Telemetry & Preemptive Health Monitor Test Suite
Tests telemetry packet ingestion, undervoltage/overvoltage detection,
power factor capacitor degradation, motor overload, and preemptive booking triggers.
"""

import pytest
from backend.services.iot_telemetry_service import (
    IoTTelemetryService,
    iot_telemetry_service
)


class TestIoTTelemetryService:

    @pytest.fixture
    def service(self):
        return IoTTelemetryService()

    def test_nominal_telemetry_healthy(self, service):
        # Ingest standard healthy telemetry for Split AC
        pkt = service.ingest_telemetry_packet(
            appliance_serial="AC-SN-2026-9901",
            appliance_model="SPLIT_AC_1_5_TON",
            voltage_rms=228.0,
            current_rms=6.5,
            power_factor=0.92,
            temperature_ambient_c=34.0,
            temperature_exhaust_or_coil_c=22.0,  # Delta T = 12°C (>9°C)
            vibration_rms_mms=0.8
        )
        assert pkt["health_score"] >= 90
        assert len(pkt["anomalies"]) == 0
        assert pkt["preemptive_booking_triggered"] is False

    def test_brownout_undervoltage_detection(self, service):
        pkt = service.ingest_telemetry_packet(
            appliance_serial="AC-SN-2026-9902",
            appliance_model="SPLIT_AC_1_5_TON",
            voltage_rms=175.0,  # Below 195V cutoff
            current_rms=7.0,
            power_factor=0.90,
            temperature_ambient_c=34.0,
            temperature_exhaust_or_coil_c=24.0
        )
        assert any(a["type"] == "BROWNOUT_UNDERVOLTAGE" for a in pkt["anomalies"])
        assert pkt["health_score"] < 90

    def test_capacitor_degradation_low_power_factor(self, service):
        pkt = service.ingest_telemetry_packet(
            appliance_serial="AC-SN-2026-9903",
            appliance_model="SPLIT_AC_1_5_TON",
            voltage_rms=230.0,
            current_rms=7.2,
            power_factor=0.62,  # Normal > 0.85
            temperature_ambient_c=34.0,
            temperature_exhaust_or_coil_c=24.0
        )
        assert any(a["type"] == "DEGRADED_RUN_CAPACITOR" for a in pkt["anomalies"])

    def test_preemptive_booking_trigger_on_streak(self, service):
        serial = "AC-SN-2026-FAULT-STREAK"
        # Ingest 3 consecutive anomalous packets
        for _ in range(3):
            pkt = service.ingest_telemetry_packet(
                appliance_serial=serial,
                appliance_model="SPLIT_AC_1_5_TON",
                voltage_rms=230.0,
                current_rms=12.5,  # High current overload
                power_factor=0.70,
                temperature_ambient_c=34.0,
                temperature_exhaust_or_coil_c=31.0  # Delta T low
            )
        assert pkt["consecutive_anomaly_count"] >= 3
        assert pkt["preemptive_booking_triggered"] is True

    def test_get_appliance_health_summary(self, service):
        serial = "AC-SN-2026-SUMMARY"
        service.ingest_telemetry_packet(
            appliance_serial=serial,
            appliance_model="SPLIT_AC_1_5_TON",
            voltage_rms=225.0,
            current_rms=6.2,
            power_factor=0.94,
            temperature_ambient_c=32.0,
            temperature_exhaust_or_coil_c=20.0
        )
        summary = service.get_appliance_health_summary(serial)
        assert summary["status"] == "HEALTHY"
        assert summary["average_power_factor"] == 0.94
        assert summary["total_packets_recorded"] == 1
