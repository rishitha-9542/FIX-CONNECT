"""
FixConnect - IoT Appliance Telemetry & Preemptive Health Monitoring Service
Ingests current, voltage, vibration, and thermal telemetry; detects power factor
capacitor failure, Locked Rotor Amps (LRA) compressor seizure, and triggers
preemptive proactive maintenance bookings before complete breakdown.
"""

import math
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple


class IoTTelemetryService:
    """
    Simulated Edge & Cloud IoT Diagnostic Pipeline for FixConnect Smart Appliances.
    Monitors electrical harmonics, motor vibrations, and thermodynamic delta T.
    """

    # Baseline operating parameters for typical domestic appliances in India (230V / 50Hz)
    NOMINAL_SPECS = {
        "SPLIT_AC_1_5_TON": {
            "voltage_min": 195.0,
            "voltage_max": 253.0,
            "running_current_amps": 6.8,
            "startup_lra_max_amps": 32.0,
            "power_factor_min": 0.85,
            "delta_t_min_celsius": 9.0  # Return air temp - Supply air temp
        },
        "DOUBLE_DOOR_FRIDGE": {
            "voltage_min": 180.0,
            "voltage_max": 260.0,
            "running_current_amps": 1.2,
            "startup_lra_max_amps": 7.5,
            "power_factor_min": 0.80,
            "delta_t_min_celsius": 18.0  # Ambient temp - Freezer temp
        },
        "FRONT_LOAD_WASHER": {
            "voltage_min": 200.0,
            "voltage_max": 250.0,
            "running_current_amps": 9.5,  # During heating phase
            "spin_vibration_max_mms": 4.5,  # mm/s RMS vibration threshold
            "power_factor_min": 0.82
        },
        "RO_WATER_PURIFIER": {
            "voltage_min": 160.0,
            "voltage_max": 260.0,
            "pump_current_amps": 1.5,
            "flow_rate_lph_min": 12.0,
            "tds_reduction_ratio_min": 0.85  # (Inlet TDS - Outlet TDS) / Inlet TDS
        }
    }

    def __init__(self):
        # In-memory historical telemetry logs keyed by appliance_serial_no
        self.telemetry_history: Dict[str, List[Dict[str, Any]]] = {}
        # Consecutive anomaly counter for preemptive booking triggers
        self.anomaly_streaks: Dict[str, int] = {}

    def ingest_telemetry_packet(
        self,
        appliance_serial: str,
        appliance_model: str,
        voltage_rms: float,
        current_rms: float,
        power_factor: float,
        temperature_ambient_c: float,
        temperature_exhaust_or_coil_c: float,
        vibration_rms_mms: float = 0.5,
        water_tds_ppm: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Ingests a live telemetry sample packet from an appliance sensor node.
        Analyzes for electrical stress, thermal failure, or mechanical imbalance.
        """
        timestamp = datetime.now()
        specs = self.NOMINAL_SPECS.get(appliance_model, self.NOMINAL_SPECS["SPLIT_AC_1_5_TON"])

        anomalies = []
        health_penalties = 0

        # 1. Voltage range check (Indian Grid fluctuations)
        if voltage_rms < specs.get("voltage_min", 195.0):
            anomalies.append({
                "type": "BROWNOUT_UNDERVOLTAGE",
                "severity": "WARNING",
                "detail": f"Voltage {voltage_rms}V is below safe cutoff ({specs['voltage_min']}V)"
            })
            health_penalties += 15
        elif voltage_rms > specs.get("voltage_max", 253.0):
            anomalies.append({
                "type": "OVERVOLTAGE_SURGE",
                "severity": "CRITICAL",
                "detail": f"Voltage {voltage_rms}V exceeds maximum surge withstand ({specs['voltage_max']}V)"
            })
            health_penalties += 25

        # 2. Power Factor check (Capacitor wear indicator)
        min_pf = specs.get("power_factor_min", 0.85)
        if power_factor < min_pf:
            anomalies.append({
                "type": "DEGRADED_RUN_CAPACITOR",
                "severity": "HIGH",
                "detail": f"Power factor {power_factor:.2f} is under {min_pf:.2f}. Run capacitor microfarad capacitance degraded."
            })
            health_penalties += 30

        # 3. Current RMS check (Compressor / Motor Locked Rotor or Gas Loss)
        rated_current = specs.get("running_current_amps", 6.8)
        if current_rms > (rated_current * 1.6):
            anomalies.append({
                "type": "OVERCURRENT_MOTOR_OVERLOAD",
                "severity": "CRITICAL",
                "detail": f"Current {current_rms:.2f}A is dangerously above rated {rated_current:.2f}A (possible compressor mechanical lock or choked capillary)."
            })
            health_penalties += 40
        elif current_rms < (rated_current * 0.45) and current_rms > 0.5:
            # Running with abnormally low current usually indicates refrigerant loss
            anomalies.append({
                "type": "LOW_REFRIGERANT_CHARGE",
                "severity": "HIGH",
                "detail": f"Current {current_rms:.2f}A is unusually low for running cycle. Probable gas leakage."
            })
            health_penalties += 35

        # 4. Thermal Delta T check
        delta_t = abs(temperature_ambient_c - temperature_exhaust_or_coil_c)
        min_delta_t = specs.get("delta_t_min_celsius", 9.0)
        if delta_t < min_delta_t and current_rms > 1.0:
            anomalies.append({
                "type": "THERMODYNAMIC_INEFFICIENCY",
                "severity": "MEDIUM",
                "detail": f"Temperature differential Delta T ({delta_t:.1f}°C) is below target threshold ({min_delta_t:.1f}°C)."
            })
            health_penalties += 20

        # 5. Vibration check (Washing Machine / Fan Blower)
        max_vib = specs.get("spin_vibration_max_mms", 4.5)
        if vibration_rms_mms > max_vib:
            anomalies.append({
                "type": "EXCESSIVE_MECHANICAL_VIBRATION",
                "severity": "HIGH",
                "detail": f"Vibration {vibration_rms_mms:.2f} mm/s exceeds safe limit ({max_vib} mm/s). Damper shock or bearing worn."
            })
            health_penalties += 25

        # Update anomaly streak
        if anomalies:
            self.anomaly_streaks[appliance_serial] = self.anomaly_streaks.get(appliance_serial, 0) + 1
        else:
            self.anomaly_streaks[appliance_serial] = max(0, self.anomaly_streaks.get(appliance_serial, 0) - 1)

        consecutive_faults = self.anomaly_streaks.get(appliance_serial, 0)
        preemptive_booking_required = (consecutive_faults >= 3)

        health_score = max(5, 100 - health_penalties)

        telemetry_record = {
            "appliance_serial": appliance_serial,
            "timestamp": timestamp.isoformat(),
            "voltage_rms": voltage_rms,
            "current_rms": current_rms,
            "power_factor": power_factor,
            "active_power_watts": round(voltage_rms * current_rms * power_factor, 1),
            "delta_t_celsius": round(delta_t, 1),
            "vibration_mms": vibration_rms_mms,
            "health_score": health_score,
            "anomalies": anomalies,
            "consecutive_anomaly_count": consecutive_faults,
            "preemptive_booking_triggered": preemptive_booking_required
        }

        if appliance_serial not in self.telemetry_history:
            self.telemetry_history[appliance_serial] = []
        self.telemetry_history[appliance_serial].append(telemetry_record)

        # Keep rolling window of last 50 readings per appliance
        if len(self.telemetry_history[appliance_serial]) > 50:
            self.telemetry_history[appliance_serial].pop(0)

        return telemetry_record

    def get_appliance_health_summary(self, appliance_serial: str) -> Dict[str, Any]:
        """Returns statistical aggregate summary of appliance health."""
        history = self.telemetry_history.get(appliance_serial, [])
        if not history:
            return {
                "appliance_serial": appliance_serial,
                "status": "NO_TELEMETRY_DATA",
                "health_score": 100,
                "readings_count": 0
            }

        recent = history[-1]
        avg_pf = sum(r["power_factor"] for r in history) / len(history)
        avg_power = sum(r["active_power_watts"] for r in history) / len(history)

        return {
            "appliance_serial": appliance_serial,
            "latest_reading_time": recent["timestamp"],
            "current_health_score": recent["health_score"],
            "status": "HEALTHY" if recent["health_score"] >= 80 else ("ATTENTION_NEEDED" if recent["health_score"] >= 50 else "CRITICAL_MAINTENANCE"),
            "average_power_factor": round(avg_pf, 2),
            "average_power_watts": round(avg_power, 1),
            "active_anomalies": recent["anomalies"],
            "preemptive_booking_recommended": recent["preemptive_booking_triggered"],
            "total_packets_recorded": len(history)
        }


# Global singleton instance
iot_telemetry_service = IoTTelemetryService()
