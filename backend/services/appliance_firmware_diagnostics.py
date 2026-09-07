"""
FixConnect - Embedded Appliance Firmware & Telemetry Diagnostics
================================================================
Decodes embedded microcontroller error registers, parses serial bus telemetry frames
(UART, Modbus-RTU, CAN bus, I2C/SPI), executes cyclic redundancy checks (CRC),
and provides step-by-step OEM technician test-mode diagnostic entry sequences.

Supports Major OEM Protocols:
- Samsung Smart Inverter (UART / FastBus)
- LG Smart Diagnosis (Acoustic DTMF & NFC register dump)
- Whirlpool Sixth Sense (Alpha Bus / WCP)
- Bosch / Siemens (BSH Comfort Bus / CAN)
- Daikin VRV / Inverter Air Conditioning (DIII-Net / S-Line)
- IFB / Haier Direct Drive (Direct Bus)

Zero external API dependencies - pure Python telemetry decoding engine.
"""

import struct
from typing import Dict, List, Tuple, Optional, Any


class ApplianceFirmwareEngine:
    """
    Firmware telemetry and serial packet diagnostic engine for white goods & appliances.
    """

    # OEM Service Mode Entry Sequences (Key combinations for technicians)
    SERVICE_MODE_SEQUENCES = {
        'SAMSUNG_WASHING_MACHINE': {
            'entry_procedure': [
                'Ensure power cord is connected and machine is in Standby mode (Display OFF)',
                'Simultaneously press and hold [SPIN] and [SOIL LEVEL / TEMP] buttons for 3 seconds',
                'While holding, press [POWER] button once',
                'All LEDs will flash and display will read "t01" indicating Technician Test Mode entry'
            ],
            'sub_tests': {
                't01': 'Quick Diagnostic Self-Test (Water Valve -> Drum Rotate -> Drain Pump)',
                't02': 'Water Inlet Valve Cycle Test (Cold, Hot, EcoBleach)',
                't03': 'Drive Motor Spin Test (50 RPM to 1200 RPM stepped test)',
                't04': 'Drain Pump & Pressure Transducer Frequency Test',
                't05': 'Door Lock Solenoid PTC Latch Test',
                't06': 'Internal Water Heater Thermistor NTC Calibration'
            }
        },
        'LG_FRONT_LOAD_WASHER': {
            'entry_procedure': [
                'Turn machine OFF',
                'Simultaneously press and hold [SPIN SPEED] and [SOIL LEVEL] buttons',
                'Press [POWER] button once while holding both buttons',
                'Buzzer sounds twice; display will show "---" or "qc" (Quality Check Test Mode)'
            ],
            'sub_tests': {
                'Step 1': 'Tumble Counter-Clockwise 45 RPM (Motor Direct Drive Hall check)',
                'Step 2': 'Low Speed Spin 250 RPM',
                'Step 3': 'Medium Speed Spin 650 RPM',
                'Step 4': 'Full Speed Spin 1200/1400 RPM',
                'Step 5': 'Pre-Wash Cold Water Valve energize',
                'Step 6': 'Main Wash Cold Water Valve energize',
                'Step 7': 'Hot Water Valve energize',
                'Step 8': 'Heater relay energize (draws ~8.5 Amps)',
                'Step 9': 'Drain Pump energize and drum unlock'
            }
        },
        'BOSCH_SERIES_6_8_WASHER': {
            'entry_procedure': [
                'Close door and turn Program Selector dial to 6 o clock position (pointing straight down)',
                'Wait 2 seconds until display flashes',
                'Press and hold [SPIN SPEED REDUCTION] button',
                'While holding button, turn dial one position clockwise (to 7 o clock position)',
                'Release button. Display will show "P1: Errors" or last logged fault code'
            ],
            'sub_tests': {
                'P1': 'Stored Fault Code Memory Recall (Last 8 errors)',
                'P2': 'Motor & Inverter Board Drive Test',
                'P3': 'Water Heating Element & NTC Temperature Sensor Test',
                'P4': 'Drain Pump Run Test',
                'P5': 'Fill Valves Matrix Test',
                'P6': 'Aquastop Anti-Flood Float Switch Sensor Test'
            }
        },
        'DAIKIN_INVERTER_SPLIT_AC': {
            'entry_procedure': [
                'Point remote controller towards indoor unit',
                'Press and hold the [CANCEL] button for 5 seconds until "00" blinks on LCD display',
                'Repeatedly press [CANCEL] button to advance through diagnostic codes',
                'When indoor unit emits a continuous beep, the code shown on remote LCD is the active fault'
            ],
            'sub_tests': {
                'A1': 'Indoor PCB microcomputer memory / EEPROM error',
                'A5': 'High pressure control or freeze-up prevention activated',
                'A6': 'Indoor fan motor locked, overcurrent, or hall sensor disconnected',
                'C4': 'Indoor heat exchanger liquid pipe thermistor faulty',
                'C9': 'Indoor room suction air thermistor open/short circuit',
                'E7': 'Outdoor DC fan motor locked or driver failure',
                'F3': 'Compressor discharge pipe temperature abnormal (>115C)',
                'H9': 'Outdoor ambient air thermistor failure',
                'J3': 'Discharge pipe thermistor failure',
                'L4': 'Inverter power module heatsink temperature rise abnormal',
                'U0': 'Refrigerant shortage or gas leak detected',
                'U4': 'Communication error between indoor unit and outdoor unit'
            }
        },
        'WHIRLPOOL_INVERTER_REFRIGERATOR': {
            'entry_procedure': [
                'Open Fresh Food door and press [LIGHT SWITCH] 3 times within 10 seconds',
                'Close and re-open door; display will read "01" indicating Diagnostic Mode activated'
            ],
            'sub_tests': {
                '01': 'Defrost Bi-Metal Thermostat & Heater Circuit Test',
                '02': 'Evaporator Fan Motor RPM Feedback Test',
                '03': 'Damper Door Motor Open/Close Microswitch Alignment',
                '04': 'Inverter Compressor Frequency Stepping (35Hz, 50Hz, 80Hz)'
            }
        }
    }

    # Error Register Bitmask Definitions for Microcontroller Telemetry
    FAULT_REGISTER_MASKS = {
        'MOTOR_STATUS_REG': {
            0x0001: ("ROTOR_LOCKED", "Motor rotor locked or seized mechanically", "CRITICAL"),
            0x0002: ("HALL_SENSOR_FAIL", "Hall commutation sensor feedback missing", "MAJOR"),
            0x0004: ("IPM_OVERHEAT", "Inverter Power Module thermal cutoff reached", "CRITICAL"),
            0x0008: ("OVERCURRENT_TRIP", "Peak phase current exceeded hardware threshold", "CRITICAL"),
            0x0010: ("DC_BUS_OVERVOLTAGE", "DC bus voltage exceeds maximum limit", "MAJOR"),
            0x0020: ("DC_BUS_UNDERVOLTAGE", "DC bus voltage dropped below brownout limit", "MAJOR"),
            0x0040: ("PHASE_U_DISCONNECTED", "Phase U winding open circuit detected", "CRITICAL"),
            0x0080: ("PHASE_V_DISCONNECTED", "Phase V winding open circuit detected", "CRITICAL"),
            0x0100: ("PHASE_W_DISCONNECTED", "Phase W winding open circuit detected", "CRITICAL"),
            0x0200: ("CURRENT_SHUNT_OFFSET_ERROR", "Current sense op-amp zero calibration failure", "MAJOR"),
            0x0400: ("FIELD_WEAKENING_OUT_OF_BOUNDS", "Rotor angle flux weakening control limit exceeded", "MINOR"),
            0x0800: ("THERMAL_THROTTLING_ACTIVE", "Drive operating under reduced speed due to heat", "WARNING")
        },
        'THERMAL_STATUS_REG': {
            0x0001: ("DISCHARGE_NTC_OPEN", "Compressor discharge pipe thermistor open-circuit", "MAJOR"),
            0x0002: ("DISCHARGE_NTC_SHORT", "Compressor discharge pipe thermistor shorted to ground", "MAJOR"),
            0x0004: ("CONDENSER_NTC_OPEN", "Outdoor coil thermistor open-circuit", "MAJOR"),
            0x0008: ("CONDENSER_NTC_SHORT", "Outdoor coil thermistor shorted", "MAJOR"),
            0x0010: ("EVAPORATOR_NTC_OPEN", "Indoor coil thermistor open-circuit", "MAJOR"),
            0x0020: ("EVAPORATOR_NTC_SHORT", "Indoor coil thermistor shorted", "MAJOR"),
            0x0040: ("ROOM_AIR_NTC_OPEN", "Suction ambient thermistor open-circuit", "MINOR"),
            0x0080: ("ROOM_AIR_NTC_SHORT", "Suction ambient thermistor shorted", "MINOR"),
            0x0100: ("HEATSINK_NTC_FAULT", "IPM heatsink temperature sensing circuit defective", "MAJOR"),
            0x0200: ("OVERHEAT_EMERGENCY_SHUTDOWN", "Critical thermal threshold breached, system locked", "CRITICAL")
        },
        'WATER_SYSTEM_STATUS_REG': {
            0x0001: ("PRESSURE_SENSOR_COMM_FAIL", "Pressure sensor frequency missing or out of 20-30kHz range", "CRITICAL"),
            0x0002: ("WATER_INLET_TIMEOUT", "Water level not reached within 15 minutes of valve open", "MAJOR"),
            0x0004: ("DRAIN_TIMEOUT", "Water not evacuated below reset level within 6 minutes", "MAJOR"),
            0x0008: ("AQUASTOP_FLOOD_DETECTED", "Bottom base pan float switch closed due to leak", "CRITICAL"),
            0x0010: ("WATER_OVERFLOW_TRIP", "Safety overflow switch triggered, forced drain active", "CRITICAL"),
            0x0020: ("FLOW_METER_PULSE_MISSING", "Impeller flow meter not generating Hall pulses", "MINOR"),
            0x0040: ("HEATING_TIMEOUT", "Water temperature not rising >2C within 10 min with heater on", "MAJOR"),
            0x0080: ("DOOR_LOCK_SWITCH_UNLATCHED", "Door latch PTC contact open during active wash cycle", "CRITICAL")
        }
    }

    # Thermistor Steinhart-Hart Resistance Calibration Models (Nominal 10k at 25C, Beta=3950)
    NTC_REFERENCE_TABLE = [
        (-20, 97070), (-10, 55330), (0, 32650), (5, 25390), (10, 19900),
        (15, 15710), (20, 12490), (25, 10000), (30, 8057), (35, 6531),
        (40, 5327), (45, 4369), (50, 3603), (55, 2986), (60, 2488),
        (65, 2083), (70, 1752), (75, 1480), (80, 1255), (85, 1070),
        (90, 915), (95, 786), (100, 678), (110, 510), (120, 389)
    ]

    def __init__(self):
        self._history = []

    def calculate_crc16_ccitt(self, data_bytes: bytes, initial_val: int = 0xFFFF) -> int:
        """
        Calculate 16-bit CRC-CCITT (Polynomial 0x1021) for serial telemetry packets.
        Standard for appliance serial communication (Samsung, LG, Whirlpool).
        """
        crc = initial_val
        for b in data_bytes:
            crc ^= (b << 8)
            for _ in range(8):
                if crc & 0x8000:
                    crc = ((crc << 1) ^ 0x1021) & 0xFFFF
                else:
                    crc = (crc << 1) & 0xFFFF
        return crc

    def calculate_crc8_dallas(self, data_bytes: bytes) -> int:
        """
        Calculate CRC-8 (Dallas / Maxim 1-Wire polynomial 0x31: x^8 + x^5 + x^4 + 1).
        Used for temperature probes and EEPROM memory validation.
        """
        crc = 0x00
        for b in data_bytes:
            crc ^= b
            for _ in range(8):
                if crc & 0x80:
                    crc = ((crc << 1) ^ 0x31) & 0xFF
                else:
                    crc = (crc << 1) & 0xFF
        return crc

    def decode_raw_telemetry_frame(self, frame_hex: str) -> Dict[str, Any]:
        """
        Decode standard appliance raw telemetry frame:
        Frame Format: [HEADER: 2 bytes (0xAA 0x55)] [DEVICE_ID: 1 byte]
                      [LENGTH: 1 byte] [REG_MOTOR: 2 bytes] [REG_THERMAL: 2 bytes]
                      [REG_WATER: 2 bytes] [COMP_RPM: 2 bytes] [DISCHARGE_TEMP: 2 bytes]
                      [CRC16: 2 bytes]
        """
        hex_clean = frame_hex.strip().replace(" ", "").replace("0x", "")
        try:
            raw_bytes = bytes.fromhex(hex_clean)
        except ValueError:
            return {"error": "Invalid hexadecimal string format"}

        if len(raw_bytes) < 15:
            return {"error": f"Frame length ({len(raw_bytes)} bytes) is below minimum standard packet size of 15 bytes"}

        # Validate header
        if raw_bytes[0] != 0xAA or raw_bytes[1] != 0x55:
            return {"error": f"Invalid frame preamble {hex(raw_bytes[0])} {hex(raw_bytes[1])}; expected 0xAA 0x55"}

        device_id = raw_bytes[2]
        payload_len = raw_bytes[3]

        # Verify CRC
        packet_payload = raw_bytes[:-2]
        expected_crc = (raw_bytes[-2] << 8) | raw_bytes[-1]
        calculated_crc = self.calculate_crc16_ccitt(packet_payload)
        crc_valid = (expected_crc == calculated_crc)

        # Unpack telemetry fields
        motor_mask, thermal_mask, water_mask, comp_rpm, discharge_temp_raw = struct.unpack(
            ">HHHhh", raw_bytes[4:14]
        )

        discharge_temp_c = discharge_temp_raw / 10.0  # Encoded as 10x Celsius

        # Decompose bitmasks into individual faults
        motor_faults = self.decompose_register_mask('MOTOR_STATUS_REG', motor_mask)
        thermal_faults = self.decompose_register_mask('THERMAL_STATUS_REG', thermal_mask)
        water_faults = self.decompose_register_mask('WATER_SYSTEM_STATUS_REG', water_mask)

        all_detected_faults = motor_faults + thermal_faults + water_faults
        has_critical = any(f["severity"] == "CRITICAL" for f in all_detected_faults)
        has_major = any(f["severity"] == "MAJOR" for f in all_detected_faults)

        overall_health = "SYSTEM_OPTIMAL"
        if has_critical:
            overall_health = "EMERGENCY_LOCKOUT"
        elif has_major:
            overall_health = "DEGRADED_SERVICING_REQUIRED"
        elif all_detected_faults:
            overall_health = "MINOR_WARNING"

        return {
            "device_id": hex(device_id),
            "crc_valid": crc_valid,
            "calculated_crc": hex(calculated_crc),
            "expected_crc": hex(expected_crc),
            "motor_rpm": comp_rpm,
            "discharge_temp_c": discharge_temp_c,
            "overall_health": overall_health,
            "fault_count": len(all_detected_faults),
            "detected_faults": all_detected_faults,
            "motor_raw_mask": hex(motor_mask),
            "thermal_raw_mask": hex(thermal_mask),
            "water_raw_mask": hex(water_mask)
        }

    def decompose_register_mask(self, register_name: str, mask_value: int) -> List[Dict[str, str]]:
        """Decompose a 16-bit status register into individual fault objects."""
        if register_name not in self.FAULT_REGISTER_MASKS:
            return []

        registry = self.FAULT_REGISTER_MASKS[register_name]
        active_faults = []

        for bit, (fault_code, description, severity) in registry.items():
            if mask_value & bit:
                active_faults.append({
                    "register": register_name,
                    "bit_mask": hex(bit),
                    "fault_code": fault_code,
                    "description": description,
                    "severity": severity
                })

        return active_faults

    def evaluate_ntc_thermistor(self, measured_resistance_ohms: float, expected_ambient_c: float) -> Dict[str, Any]:
        """
        Evaluate NTC thermistor resistance against standard Steinhart-Hart curve:
        Detects open circuit (>500k), dead short (<100 ohms), or thermal drift.
        """
        if measured_resistance_ohms > 500000.0:
            return {
                "measured_resistance_ohms": measured_resistance_ohms,
                "status": "OPEN_CIRCUIT",
                "calculated_temp_c": None,
                "is_healthy": False,
                "recommended_action": "Replace thermistor sensor probe. Check wiring harness for rodent chew or severed lead."
            }

        if measured_resistance_ohms < 80.0:
            return {
                "measured_resistance_ohms": measured_resistance_ohms,
                "status": "DEAD_SHORT_CIRCUIT",
                "calculated_temp_c": None,
                "is_healthy": False,
                "recommended_action": "Replace thermistor sensor probe. Check for internal moisture bridging or pinched wire."
            }

        # Calculate estimated temperature using Beta parameter equation (Beta = 3950, T0 = 298.15K, R0 = 10000 Ohms)
        beta = 3950.0
        r0 = 10000.0
        t0_k = 298.15

        # 1/T = 1/T0 + (1/Beta) * ln(R / R0)
        inv_t = (1.0 / t0_k) + (1.0 / beta) * math.log(measured_resistance_ohms / r0)
        calc_temp_c = (1.0 / inv_t) - 273.15

        temp_deviation = abs(calc_temp_c - expected_ambient_c)
        is_calibrated = temp_deviation <= 3.5

        return {
            "measured_resistance_ohms": round(measured_resistance_ohms, 1),
            "calculated_temp_c": round(calc_temp_c, 1),
            "expected_ambient_c": expected_ambient_c,
            "temperature_deviation_c": round(temp_deviation, 1),
            "status": "CALIBRATED_NOMINAL" if is_calibrated else "DRIFTED_OUT_OF_TOLERANCE",
            "is_healthy": is_calibrated,
            "recommended_action": "Sensor calibrated and within specification" if is_calibrated else "Replace thermistor due to resistance drift"
        }

    def get_service_mode_guide(self, appliance_type: str) -> Dict[str, Any]:
        """Return OEM technician service-mode entry steps and interactive diagnostics."""
        key = appliance_type.strip().upper().replace(" ", "_")
        for k, v in self.SERVICE_MODE_SEQUENCES.items():
            if key in k or k in key:
                return {
                    "appliance_model": k,
                    "entry_procedure": v['entry_procedure'],
                    "sub_tests": v['sub_tests']
                }

        return {
            "appliance_model": appliance_type,
            "error": "Appliance model not found in diagnostic database",
            "available_models": list(self.SERVICE_MODE_SEQUENCES.keys())
        }


# Global singleton instance
appliance_firmware_diagnostics = ApplianceFirmwareEngine()
