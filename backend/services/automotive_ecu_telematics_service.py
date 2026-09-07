"""
FixConnect - Automotive & EV Telematics Diagnostic Trouble Code (DTC) Engine
=============================================================================
Comprehensive OBD-II / SAE J2012 standard diagnostic trouble code database,
Parameter ID (PID) mode 01 live streaming decoder, and CAN bus (ISO 15765-4) frame analyzer
for electric vehicles (EV), hybrid drive inverters, and onboard electronics.

Zero external dependencies - 100% pure Python computational engine.
"""

from typing import Dict, List, Tuple, Optional, Any


class AutomotiveECUEngine:
    """
    Automotive On-Board Diagnostics (OBD-II / UDS) and EV powertrain telemetry engine.
    """

    # Standard SAE J1979 Mode 01 Parameter IDs (PIDs)
    STANDARD_PIDS = {
        0x04: {'name': 'CALCULATED_ENGINE_LOAD', 'unit': '%', 'formula': lambda b: (b[0] / 255.0) * 100.0},
        0x05: {'name': 'ENGINE_COOLANT_TEMP', 'unit': 'deg C', 'formula': lambda b: b[0] - 40.0},
        0x06: {'name': 'SHORT_TERM_FUEL_TRIM_B1', 'unit': '%', 'formula': lambda b: ((b[0] - 128) / 128.0) * 100.0},
        0x07: {'name': 'LONG_TERM_FUEL_TRIM_B1', 'unit': '%', 'formula': lambda b: ((b[0] - 128) / 128.0) * 100.0},
        0x0C: {'name': 'ENGINE_MOTOR_RPM', 'unit': 'RPM', 'formula': lambda b: ((b[0] * 256.0) + b[1]) / 4.0},
        0x0D: {'name': 'VEHICLE_SPEED', 'unit': 'km/h', 'formula': lambda b: b[0]},
        0x0E: {'name': 'TIMING_ADVANCE', 'unit': 'deg', 'formula': lambda b: (b[0] / 2.0) - 64.0},
        0x0F: {'name': 'INTAKE_AIR_TEMP', 'unit': 'deg C', 'formula': lambda b: b[0] - 40.0},
        0x10: {'name': 'MAF_AIR_FLOW_RATE', 'unit': 'g/s', 'formula': lambda b: ((b[0] * 256.0) + b[1]) / 100.0},
        0x11: {'name': 'THROTTLE_POSITION', 'unit': '%', 'formula': lambda b: (b[0] / 255.0) * 100.0},
        0x1F: {'name': 'RUN_TIME_SINCE_START', 'unit': 'seconds', 'formula': lambda b: (b[0] * 256.0) + b[1]},
        0x2F: {'name': 'FUEL_TANK_LEVEL', 'unit': '%', 'formula': lambda b: (b[0] / 255.0) * 100.0},
        0x42: {'name': 'CONTROL_MODULE_VOLTAGE', 'unit': 'Volts', 'formula': lambda b: ((b[0] * 256.0) + b[1]) / 1000.0},
        0x5C: {'name': 'ENGINE_OIL_TEMP', 'unit': 'deg C', 'formula': lambda b: b[0] - 40.0}
    }

    # Authoritative SAE J2012 Diagnostic Trouble Code (DTC) Encyclopedia
    DTC_DATABASE = {
        # Powertrain Hybrid / Electric Inverter Codes (P0Axx - P0Cxx)
        'P0A06': {
            'system': 'DC/DC CONVERTER',
            'title': 'DC/DC Converter Status Circuit Low',
            'severity': 'HIGH',
            'description': 'The high-voltage to 12V auxiliary DC/DC buck converter status signal indicates under-voltage or thermal shutdown.',
            'symptoms': ['12V auxiliary battery draining', 'Dashboard red battery warning lamp glowing', 'High-voltage contactor opens'],
            'test_points': ['Measure high-voltage input across converter (300V-400V DC)', 'Test 12V output rail under 50A load', 'Inspect 100A HV DC fuse']
        },
        'P0A07': {
            'system': 'DC/DC CONVERTER',
            'title': 'DC/DC Converter Status Circuit High',
            'severity': 'MEDIUM',
            'description': 'DC/DC converter feedback voltage exceeds maximum over-voltage protection clamp threshold.',
            'symptoms': ['Headlamp bulbs blowing', 'Auxiliary ECU overvoltage logging'],
            'test_points': ['Check voltage regulator sense feedback wire', 'Inspect ground lug bonding on converter housing']
        },
        'P0A1F': {
            'system': 'BATTERY_MANAGEMENT_SYSTEM',
            'title': 'Battery Energy Control Module (BECM) Internal Processor Fault',
            'severity': 'CRITICAL',
            'description': 'Internal microcomputer ROM/RAM checksum error or watchdog timer trip inside high-voltage battery ECU.',
            'symptoms': ['Vehicle refuses to shift into READY drive mode', 'High-voltage main relay contactors locked open'],
            'test_points': ['Verify +12V unswitched and switched power rails to BECM', 'Inspect CAN bus communication termination (60 ohms across CAN_H and CAN_L)']
        },
        'P0A2B': {
            'system': 'DRIVE_MOTOR_TRACTION',
            'title': 'Drive Motor "A" Temperature Sensor Circuit Range/Performance',
            'severity': 'HIGH',
            'description': 'Stator winding embedded PT100/PT1000 or NTC thermistor reading deviates by >25C from redundant sensor.',
            'symptoms': ['Inverter throttles maximum vehicle acceleration torque to protect motor', 'Cooling pump runs at 100% continuous duty'],
            'test_points': ['Measure resistance across motor temperature sensor pins', 'Check for harness shielding chafing against motor casing']
        },
        'P0A38': {
            'system': 'MOTOR_INVERTER_GATE_DRIVE',
            'title': 'Motor Inverter Temperature Sensor Circuit High',
            'severity': 'HIGH',
            'description': 'Inverter IGBT power module baseplate temperature sensor reading open-circuit (>150C sensed).',
            'symptoms': ['Hybrid powertrain system shutdown', 'Inverter emergency lockout active'],
            'test_points': ['Check sensor connector plug seated on IPM driver card', 'Measure thermistor nominal resistance']
        },
        'P0A78': {
            'system': 'MOTOR_INVERTER_IPM',
            'title': 'Drive Motor "A" Inverter Performance / Current Offset Trip',
            'severity': 'CRITICAL',
            'description': 'Inverter current transducer (Hall effect sensor) zero-point calibration drift detected during boot self-test.',
            'symptoms': ['Severe drivetrain shudder upon gentle acceleration', 'Immediate High-Voltage system shutdown'],
            'test_points': ['Inspect phase U/V/W current sensors for magnetic core cracking', 'Verify +15V and -15V dual-rail op-amp supply']
        },
        'P0A7F': {
            'system': 'HIGH_VOLTAGE_BATTERY',
            'title': 'Hybrid Battery Pack Deterioration / Capacity Fade',
            'severity': 'HIGH',
            'description': 'Internal resistance of battery block exceeds allowable threshold, or calculated Ah capacity dropped below 60% of original rating.',
            'symptoms': ['Rapid battery bar depletion on dashboard', 'Engine starts frequently at idle', 'Reduced EV-only driving range'],
            'test_points': ['Perform active load delta-V logging across all 28 NiMH or 96 LiFePO4 cell blocks', 'Identify individual weak cell blocks exceeding 0.3V dispersion']
        },
        'P0A80': {
            'system': 'HIGH_VOLTAGE_BATTERY',
            'title': 'Replace Hybrid Battery Pack',
            'severity': 'CRITICAL',
            'description': 'Battery Management ECU detected irreversible cell block divergence or cell polarity reversal during regenerative braking.',
            'symptoms': ['Check Hybrid System master warning triangle', 'Regenerative braking disabled'],
            'test_points': ['Measure individual cell block voltages under 40A discharge load', 'Inspect copper cell busbar interconnects for green copper corrosion']
        },
        'P0A93': {
            'system': 'INVERTER_COOLING_SYSTEM',
            'title': 'Inverter Cooling System Performance / Water Pump Stalled',
            'severity': 'HIGH',
            'description': 'Inverter heat sink temperature rising rapidly without coolant circulation detected.',
            'symptoms': ['Inverter coolant reservoir boiling or motionless with power ON', 'Vehicle enters limp-home mode'],
            'test_points': ['Inspect 12V brushless electric inverter water pump (must vibrate and circulate fluid when IGN on)', 'Bleed air from inverter coolant radiator circuit']
        },
        'P0AA6': {
            'system': 'HIGH_VOLTAGE_ISOLATION',
            'title': 'Hybrid Battery Voltage System Isolation Fault',
            'severity': 'CRITICAL',
            'description': 'Loss of electrical isolation between high-voltage bus (300V+) and chassis ground (<100k ohms sensed). Ground fault risk.',
            'symptoms': ['Vehicle disabled for safety', 'Zero voltage at orange high-voltage cables'],
            'test_points': ['Disconnect AC compressor HV cable and re-test insulation (frequent internal scroll compressor motor winding short)', 'Test battery module electrolyte leak bridging to metal casing']
        },
        # General Powertrain Electronic Sensor Codes (P01xx - P03xx)
        'P0101': {
            'system': 'AIR_INTAKE',
            'title': 'Mass or Volume Air Flow Circuit Range/Performance',
            'severity': 'MEDIUM',
            'description': 'MAF sensor signal out of rational range compared to throttle position angle and engine RPM.',
            'symptoms': ['Rough idle', 'Black tailpipe smoke', 'Sluggish acceleration response'],
            'test_points': ['Clean hot platinum wire sensor with dedicated aerosol MAF cleaner', 'Check for unmetered air leaks in rubber intake hose']
        },
        'P0113': {
            'system': 'AIR_INTAKE',
            'title': 'Intake Air Temperature Sensor 1 Circuit High Input',
            'severity': 'LOW',
            'description': 'IAT sensor circuit open or disconnected (voltage pulled high to 5.0V by ECU).',
            'symptoms': ['Hard cold starting', 'Rich fuel mixture'],
            'test_points': ['Verify sensor connector firmly plugged in', 'Measure IAT resistance (nominal 2.2k at 25C)']
        },
        'P0117': {
            'system': 'ENGINE_COOLING',
            'title': 'Engine Coolant Temperature Sensor 1 Circuit Low Input',
            'severity': 'HIGH',
            'description': 'ECT sensor signal shorted to ground, indicating false extreme high temperature (>140C).',
            'symptoms': ['Radiator cooling fans run at 100% speed immediately on ignition', 'Engine cranks long before starting'],
            'test_points': ['Check wiring harness for pinch against exhaust manifold', 'Verify ECT resistance drops smoothly as engine warms']
        },
        'P0171': {
            'system': 'FUEL_METERING',
            'title': 'System Too Lean (Bank 1)',
            'severity': 'MEDIUM',
            'description': 'Long Term Fuel Trim (LTFT) reached maximum enrichment limit (+25%) attempting to compensate for unmetered air or low fuel pressure.',
            'symptoms': ['Hesitation upon throttle tip-in', 'Misfire codes P0300 under load'],
            'test_points': ['Check fuel rail pressure with mechanical gauge (nominal 45-55 PSI)', 'Perform smoke machine intake vacuum leak test', 'Inspect PCV valve diaphragm']
        },
        'P0300': {
            'system': 'IGNITION_SYSTEM',
            'title': 'Random / Multiple Cylinder Misfire Detected',
            'severity': 'HIGH',
            'description': 'Crankshaft position sensor registered rotational deceleration irregularities across multiple cylinders.',
            'symptoms': ['Engine shaking violently at idle', 'Flashing Check Engine Light (catalytic converter damage warning)'],
            'test_points': ['Inspect spark plug electrode gap and carbon fouling', 'Test individual ignition coil on plug (COP) resistance', 'Check cylinder compression']
        },
        'P0335': {
            'system': 'ENGINE_TIMING',
            'title': 'Crankshaft Position Sensor "A" Circuit Malfunction',
            'severity': 'CRITICAL',
            'description': 'ECU not receiving magnetic reluctor wheel pulses from CKP sensor during engine cranking.',
            'symptoms': ['Engine cranks continuously but will not start (No spark, no injection)', 'Sudden engine stall while driving'],
            'test_points': ['Inspect inductive CKP sensor resistance (typically 800 to 1200 ohms)', 'Verify 5V Hall sensor power and ground', 'Inspect reluctor wheel teeth for broken tabs']
        },
        'P0420': {
            'system': 'EXHAUST_EMISSIONS',
            'title': 'Catalyst System Efficiency Below Threshold (Bank 1)',
            'severity': 'LOW',
            'description': 'Downstream oxygen sensor waveform mirrors upstream sensor, indicating loss of catalytic converter oxygen storage capacity.',
            'symptoms': ['Check engine light illuminated', 'Zero noticeable driving symptoms'],
            'test_points': ['Monitor downstream O2 sensor voltage (must stay flat around 0.65V at steady 2000 RPM)', 'Check exhaust pipe for pre-catalyst pinhole leaks']
        },
        'P0500': {
            'system': 'VEHICLE_SPEED',
            'title': 'Vehicle Speed Sensor "A" Malfunction',
            'severity': 'MEDIUM',
            'description': 'Speedometer needle dead or ABS wheel speed sensor data frame missing on CAN bus.',
            'symptoms': ['Speedometer inoperative', 'Transmission shifts hard or remains in limp gear'],
            'test_points': ['Inspect wheel speed Hall sensors on wheel hubs', 'Check tone ring for missing teeth or metal shavings']
        },

        # High-Voltage Main Relay (HVM) & Contactor Faults
        'P0AA1': {
            'system': 'HV_CONTACTORS',
            'title': 'Hybrid Battery Positive Contactor Circuit Stuck Closed',
            'severity': 'CRITICAL',
            'description': 'Main positive high-voltage contactor contacts welded shut due to severe inrush current arc.',
            'symptoms': ['High voltage remains live at inverter even when ignition is switched off', 'Contactor weld self-test failure'],
            'test_points': ['Check continuity across main contactor terminals with 12V coil unpowered (must be open circuit)', 'Inspect ceramic contactor vacuum chamber']
        },
        'P0AA2': {
            'system': 'HV_CONTACTORS',
            'title': 'Hybrid Battery Positive Contactor Circuit Stuck Open',
            'severity': 'CRITICAL',
            'description': 'Main positive contactor failed to pull in when commanded by Battery Management ECU.',
            'symptoms': ['Vehicle refuses to start', 'Zero high-voltage bus power'],
            'test_points': ['Measure 12V coil resistance (nominal 28 to 36 ohms)', 'Verify low-side MOSFET driver signal from BMS']
        },
        'P0AA4': {
            'system': 'HV_CONTACTORS',
            'title': 'Hybrid Battery Negative Contactor Circuit Stuck Closed',
            'severity': 'CRITICAL',
            'description': 'Negative high-voltage contactor contacts welded closed by electric arcing.',
            'symptoms': ['High voltage isolation risk', 'BMS safety lock active'],
            'test_points': ['Test negative contactor continuity with coil de-energized', 'Replace main contactor assembly']
        },
        'P0AA5': {
            'system': 'HV_CONTACTORS',
            'title': 'Hybrid Battery Negative Contactor Circuit Stuck Open',
            'severity': 'CRITICAL',
            'description': 'Negative main relay coil open or contacts pitted.',
            'symptoms': ['Main relay sequence aborts during pre-charge'],
            'test_points': ['Check 12V relay drive supply', 'Verify negative contactor harness continuity']
        },

        # Pre-Charge Resistor & Circuit Faults
        'P0A9B': {
            'system': 'PRECHARGE_CIRCUIT',
            'title': 'Hybrid Battery Pre-Charge Contactor Circuit High',
            'severity': 'HIGH',
            'description': 'Pre-charge relay driver circuit shorted to battery positive.',
            'symptoms': ['Pre-charge relay energized prematurely', 'BMS startup abort'],
            'test_points': ['Inspect pre-charge relay driver transistor on BMS PCB', 'Verify pre-charge resistor thermal fuse']
        },
        'P0A9C': {
            'system': 'PRECHARGE_CIRCUIT',
            'title': 'Hybrid Battery Pre-Charge Contactor Circuit Low / Open',
            'severity': 'HIGH',
            'description': 'Pre-charge relay failed to energize, preventing safe gradual charging of inverter DC bus capacitors.',
            'symptoms': ['Inverter DC bus voltage does not rise to >90% of battery pack voltage within 250ms', 'Main contactor failsafe abort'],
            'test_points': ['Measure ceramic pre-charge resistor resistance (nominal 20 to 50 ohms 50W)', 'Verify pre-charge relay coil resistance']
        },

        # Traction Motor Resolver Position Sensor Faults
        'P0A3F': {
            'system': 'TRACTION_MOTOR_RESOLVER',
            'title': 'Drive Motor "A" Position Sensor Circuit Malfunction',
            'severity': 'CRITICAL',
            'description': 'Loss of Sine/Cosine analog resolver excitation carrier feedback signals from traction motor rotor shaft.',
            'symptoms': ['Loud violent motor shudder on accelerator tip-in', 'Loss of traction motor Field-Oriented Control (FOC)', 'Powertrain emergency stop'],
            'test_points': ['Measure resolver excitation winding resistance (nominal 15 to 25 ohms)', 'Measure Sine and Cosine signal coil resistances (nominal 30 to 45 ohms balanced within 1 ohm)', 'Inspect resolver shielded twisted-pair harness for shield grounding']
        },
        'P0A40': {
            'system': 'TRACTION_MOTOR_RESOLVER',
            'title': 'Drive Motor "A" Position Sensor Circuit Range/Performance',
            'severity': 'HIGH',
            'description': 'Resolver angle tracking PLL detected phase jitter or excessive angular acceleration impossible by physics.',
            'symptoms': ['Intermittent power loss during hard vehicle acceleration', 'Regenerative braking drops out abruptly'],
            'test_points': ['Perform resolver offset calibration angle zeroing using technician scan tool', 'Inspect resolver rotor ring mounting screw torque']
        },

        # On-Board Charger (OBC) & AC Charging Faults
        'P0D27': {
            'system': 'ON_BOARD_CHARGER',
            'title': 'Battery Charger Input Voltage Too Low',
            'severity': 'MEDIUM',
            'description': 'AC mains grid voltage supplied to Type-2 charging port dropped below 170V AC RMS under load.',
            'symptoms': ['AC charging stops after 30 seconds', 'EVSE wallbox LED flashes yellow/red'],
            'test_points': ['Measure AC line voltage under active 16A/32A charging load', 'Inspect wall socket neutral pin for thermal melting/charring']
        },
        'P0D28': {
            'system': 'ON_BOARD_CHARGER',
            'title': 'Battery Charger Input Voltage Too High',
            'severity': 'HIGH',
            'description': 'AC mains supply exceeded 275V AC RMS, tripping OBC overvoltage surge protection.',
            'symptoms': ['Charging interrupted to protect PFC boost converter MOSFETs'],
            'test_points': ['Check grid supply line-to-neutral voltage with True-RMS DMM', 'Inspect line transient suppression MOV varistors']
        },
        'P0D56': {
            'system': 'CHARGING_INTERFACE_CP_PP',
            'title': 'Control Pilot (CP) Duty Cycle Signal Out of Range',
            'severity': 'MEDIUM',
            'description': '1 kHz PWM pilot communication signal from EVSE wallbox out of duty cycle tolerance (nominal 10% to 90%).',
            'symptoms': ['Vehicle refuses to initiate charging session', 'Charging port lock solenoid does not engage'],
            'test_points': ['Scope Control Pilot pin on Type-2 inlet socket (must show clean 1kHz square wave: 12V unplugged, 9V connected, 6V charging)', 'Inspect CP pilot wire shielding']
        },

        # High-Voltage Interlock Loop (HVIL)
        'P0C73': {
            'system': 'HIGH_VOLTAGE_INTERLOCK',
            'title': 'Motor Electronics Coolant Pump "A" Control Performance',
            'severity': 'HIGH',
            'description': 'HVIL loop continuity severed; safety disconnect plug or inverter cover removed while high voltage active.',
            'symptoms': ['Immediate pyrofuse or contactor emergency disconnect', 'Total high-voltage power drop'],
            'test_points': ['Verify Manual Service Disconnect (MSD) safety plug is fully inserted and locked', 'Check 12V HVIL continuity loop through inverter lid and battery pack lid']
        },

        # CAN Network Controller Communication Faults
        'U0100': {
            'system': 'CAN_BUS_COMMUNICATION',
            'title': 'Lost Communication With Engine / Hybrid Powertrain Control Module',
            'severity': 'CRITICAL',
            'description': 'Chassis gateway lost periodic heartbeat CAN message from main Powertrain ECU for over 500ms.',
            'symptoms': ['Instrument cluster lights up like Christmas tree', 'Vehicle will not start or engage gears'],
            'test_points': ['Measure terminating resistance across OBD pin 6 (CAN_H) and pin 14 (CAN_L) with battery disconnected (must be 60.0 ohms +/- 2 ohms)', 'Inspect CAN bus wiring for short to ground or +12V']
        },
        'U0110': {
            'system': 'CAN_BUS_COMMUNICATION',
            'title': 'Lost Communication With Drive Motor Control Module (Inverter)',
            'severity': 'CRITICAL',
            'description': 'Vehicle supervisory controller lost CAN bus communication with traction motor inverter gate drive ECU.',
            'symptoms': ['No drive torque', 'Inverter offline warning'],
            'test_points': ['Check +12V unswitched and ignition power to inverter ECU', 'Inspect CAN twisted pair differential signal with oscilloscope (CAN_H 2.5V-3.5V, CAN_L 1.5V-2.5V)']
        },
        'U0111': {
            'system': 'CAN_BUS_COMMUNICATION',
            'title': 'Lost Communication With Battery Energy Control Module (BMS)',
            'severity': 'CRITICAL',
            'description': 'Loss of battery pack voltage, current, and cell temperature streaming data from master BMS controller.',
            'symptoms': ['High-voltage main contactors cannot close without BMS authorization', 'EV completely immobilized'],
            'test_points': ['Verify BMS ECU wake-up line signal', 'Inspect main battery harness ground strap']
        },
        'U0129': {
            'system': 'CAN_BUS_COMMUNICATION',
            'title': 'Lost Communication With Brake System Control Module (ABS/ESC)',
            'severity': 'HIGH',
            'description': 'Regenerative braking blending disabled due to lost communication with Electronic Stability Control module.',
            'symptoms': ['ABS and ESC warning lights illuminated', 'Friction hydraulic brakes operate normally without regenerative assist'],
            'test_points': ['Inspect ABS module 38-pin harness connector for water ingress', 'Verify ABS module power fuse (40A and 25A)']
        }
    }

    def __init__(self):
        self._dtc_lookups = 0

    def lookup_dtc(self, dtc_code: str) -> Optional[Dict[str, Any]]:
        """Lookup standardized OBD-II / EV diagnostic trouble code details."""
        self._dtc_lookups += 1
        clean_code = dtc_code.strip().upper().replace(" ", "").replace("-", "")
        return self.DTC_DATABASE.get(clean_code)

    def decode_obd_pid_response(self, pid_hex: int, byte_data: List[int]) -> Dict[str, Any]:
        """Decode live standard Mode 01 PID sensor frame bytes."""
        if pid_hex not in self.STANDARD_PIDS:
            return {"error": f"PID 0x{pid_hex:02X} not supported in standard SAE J1979 decoder"}

        entry = self.STANDARD_PIDS[pid_hex]
        try:
            val = entry['formula'](byte_data)
            return {
                "pid_hex": f"0x{pid_hex:02X}",
                "parameter_name": entry['name'],
                "calculated_value": round(val, 2),
                "unit": entry['unit']
            }
        except (IndexError, TypeError) as e:
            return {"error": f"Insufficient byte data for PID calculation: {str(e)}"}

    def parse_can_bus_identifier(self, can_id: int) -> Dict[str, Any]:
        """
        Parse 11-bit standard or 29-bit extended CAN identifier:
        Extracts priority, message class, source node, and target ECU.
        """
        is_extended = can_id > 0x7FF
        if is_extended:
            priority = (can_id >> 26) & 0x07
            parameter_group = (can_id >> 8) & 0x3FFFF
            source_address = can_id & 0xFF
            return {
                "frame_type": "EXTENDED_29BIT_CAN",
                "can_id_hex": f"0x{can_id:08X}",
                "priority": priority,
                "pgn": parameter_group,
                "source_address_hex": hex(source_address)
            }
        else:
            return {
                "frame_type": "STANDARD_11BIT_CAN",
                "can_id_hex": f"0x{can_id:03X}",
                "arbitration_priority": "HIGH" if can_id < 0x200 else "NORMAL"
            }


# Global singleton instance
automotive_ecu_engine = AutomotiveECUEngine()
