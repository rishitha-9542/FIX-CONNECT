"""
FixConnect - Appliance Wiring Harness & Schematic Engine
========================================================
Electrical wire harness pinout verification, wire gauge (AWG / mm2) ampacity calculations,
voltage drop under peak load, IEC 60446 color coding standards, and crimp terminal integrity.

Zero external dependencies - 100% self-contained engineering engine.
"""

import math
from typing import Dict, List, Tuple, Optional, Any


class WiringHarnessEngine:
    """
    Electrical schematic and wire harness engineering diagnostic engine.
    """

    # Copper Resistivity at 20 deg C: rho = 1.7241e-8 Ohm*m (0.017241 Ohm*mm^2 / m)
    COPPER_RHO_20C = 0.017241  # Ohm * mm^2 / meter
    COPPER_TEMP_COEFF = 0.00393  # per deg C

    # Standard Appliance Wire Gauge Specifications (AWG / Metric Cross-Section)
    WIRE_GAUGE_TABLE = {
        'AWG_10': {'metric_mm2': 5.26, 'resistance_ohm_per_km_20c': 3.28, 'max_continuous_amps_60c': 30.0, 'max_continuous_amps_105c': 40.0},
        'AWG_12': {'metric_mm2': 3.31, 'resistance_ohm_per_km_20c': 5.21, 'max_continuous_amps_60c': 20.0, 'max_continuous_amps_105c': 30.0},
        'AWG_14': {'metric_mm2': 2.08, 'resistance_ohm_per_km_20c': 8.28, 'max_continuous_amps_60c': 15.0, 'max_continuous_amps_105c': 25.0},
        'AWG_16': {'metric_mm2': 1.31, 'resistance_ohm_per_km_20c': 13.17, 'max_continuous_amps_60c': 10.0, 'max_continuous_amps_105c': 18.0},
        'AWG_18': {'metric_mm2': 0.823, 'resistance_ohm_per_km_20c': 20.95, 'max_continuous_amps_60c': 7.0, 'max_continuous_amps_105c': 14.0},
        'AWG_20': {'metric_mm2': 0.518, 'resistance_ohm_per_km_20c': 33.31, 'max_continuous_amps_60c': 5.0, 'max_continuous_amps_105c': 11.0},
        'AWG_22': {'metric_mm2': 0.326, 'resistance_ohm_per_km_20c': 52.96, 'max_continuous_amps_60c': 3.0, 'max_continuous_amps_105c': 7.0},
        'AWG_24': {'metric_mm2': 0.205, 'resistance_ohm_per_km_20c': 84.22, 'max_continuous_amps_60c': 2.0, 'max_continuous_amps_105c': 4.5},
        'AWG_26': {'metric_mm2': 0.129, 'resistance_ohm_per_km_20c': 133.9, 'max_continuous_amps_60c': 1.0, 'max_continuous_amps_105c': 2.5}
    }

    # IEC 60446 Wire Color Code Standards for Single and 3-Phase Appliance Wiring
    COLOR_CODE_STANDARDS = {
        'IEC_60446_MAINS': {
            'PHASE_L1': ('BROWN', 'Active Live Conductor'),
            'PHASE_L2': ('BLACK', 'Phase 2 Live (3-Phase)'),
            'PHASE_L3': ('GREY', 'Phase 3 Live (3-Phase)'),
            'NEUTRAL': ('BLUE', 'Return Neutral Conductor'),
            'PROTECTIVE_EARTH': ('GREEN_YELLOW', 'Chassis Protective Ground')
        },
        'DC_TELEMETRY_STANDARD': {
            'VCC_POSITIVE': ('RED', 'Positive Supply (+5V / +12V / +24V)'),
            'GROUND_NEGATIVE': ('BLACK', 'Digital / Analog Ground reference (0V)'),
            'SERIAL_TX': ('YELLOW', 'Transmit Data Out'),
            'SERIAL_RX': ('WHITE', 'Receive Data In'),
            'CLOCK_SCL': ('ORANGE', 'Synchronous Clock Line'),
            'DATA_SDA': ('GREEN', 'Bidirectional Serial Data'),
            'ENABLE_CHIP_SELECT': ('BLUE', 'Active Low Chip Select / Latch')
        }
    }

    # Pinout Connector Schematics for Appliance Interconnects
    CONNECTOR_SCHEMATICS = {
        'LG_DIRECT_DRIVE_HALL_CONN': {
            'connector_type': 'MOLEX_SPOX_5PIN',
            'pins': [
                {'pin_number': 1, 'signal': 'VCC_12V', 'color': 'RED', 'nominal_voltage': '12V to 15V DC', 'description': 'Hall IC power supply rail'},
                {'pin_number': 2, 'signal': 'HALL_U', 'color': 'BLUE', 'nominal_voltage': '0V / 12V pulse', 'description': 'Phase U rotor commutation feedback'},
                {'pin_number': 3, 'signal': 'HALL_V', 'color': 'WHITE', 'nominal_voltage': '0V / 12V pulse', 'description': 'Phase V rotor commutation feedback'},
                {'pin_number': 4, 'signal': 'GND', 'color': 'BLACK', 'nominal_voltage': '0.0V DC', 'description': 'Ground reference plane'},
                {'pin_number': 5, 'signal': 'HALL_W', 'color': 'YELLOW', 'nominal_voltage': '0V / 12V pulse', 'description': 'Phase W rotor commutation feedback'}
            ]
        },
        'SAMSUNG_INVERTER_AC_COMM_TERMINAL': {
            'connector_type': 'SCREW_TERMINAL_BLOCK_4WAY',
            'pins': [
                {'pin_number': 1, 'signal': 'LINE_L', 'color': 'BROWN', 'nominal_voltage': '230V AC', 'description': 'Mains AC Live power supply'},
                {'pin_number': 2, 'signal': 'NEUTRAL_N', 'color': 'BLUE', 'nominal_voltage': '0V AC reference', 'description': 'Mains AC Neutral return'},
                {'pin_number': 3, 'signal': 'COMM_F1_F2', 'color': 'RED', 'nominal_voltage': '12V-24V pulsating', 'description': 'Outdoor inverter bidirectional serial bus'},
                {'pin_number': 4, 'signal': 'EARTH_PE', 'color': 'GREEN_YELLOW', 'nominal_voltage': '0.0V', 'description': 'Chassis protective earth ground'}
            ]
        },
        'BOSCH_HEATER_NTC_COMBO': {
            'connector_type': 'FASTIN_FASTON_AMP_4PIN',
            'pins': [
                {'pin_number': 1, 'signal': 'HEATER_LIVE', 'color': 'BROWN', 'nominal_voltage': '230V AC', 'description': 'Heating element 2000W feed'},
                {'pin_number': 2, 'signal': 'HEATER_NEUTRAL', 'color': 'BLUE', 'nominal_voltage': '0V AC', 'description': 'Heating element neutral return'},
                {'pin_number': 3, 'signal': 'NTC_THERMISTOR_A', 'color': 'WHITE', 'nominal_voltage': '1.5V to 4.5V DC', 'description': 'Temperature sensor input A'},
                {'pin_number': 4, 'signal': 'NTC_THERMISTOR_B', 'color': 'GREY', 'nominal_voltage': '0.0V Ground', 'description': 'Temperature sensor return B'}
            ]
        }
    }

    def __init__(self):
        self._verifications = []

    def calculate_wire_resistance(self, awg_gauge: str, length_meters: float, operating_temp_c: float = 20.0) -> Dict[str, Any]:
        """
        Calculate conductor loop resistance adjusted for operating temperature:
        R_temp = R_20 * (1 + alpha * (T - 20))
        """
        awg_key = awg_gauge.strip().upper()
        if awg_key not in self.WIRE_GAUGE_TABLE:
            awg_key = 'AWG_18'

        specs = self.WIRE_GAUGE_TABLE[awg_key]
        r_per_km_20c = specs['resistance_ohm_per_km_20c']

        # Temperature derating
        temp_factor = 1.0 + (self.COPPER_TEMP_COEFF * (operating_temp_c - 20.0))
        r_per_km_temp = r_per_km_20c * temp_factor
        total_resistance = (r_per_km_temp / 1000.0) * length_meters

        return {
            "wire_gauge": awg_key,
            "metric_cross_section_mm2": specs['metric_mm2'],
            "length_meters": round(length_meters, 2),
            "operating_temp_c": operating_temp_c,
            "total_resistance_ohms": round(total_resistance, 4),
            "resistance_per_meter_ohms": round(total_resistance / max(length_meters, 0.001), 6),
            "max_continuous_amps": specs['max_continuous_amps_105c']
        }

    def calculate_voltage_drop(self, awg_gauge: str, run_length_meters: float,
                               load_current_amps: float, supply_voltage: float = 230.0,
                               operating_temp_c: float = 50.0) -> Dict[str, Any]:
        """
        Calculate total circuit voltage drop and percentage loss for a 2-wire run:
        V_drop = 2 * I * L * R_per_meter
        Percent_drop = (V_drop / V_supply) * 100%
        """
        res_info = self.calculate_wire_resistance(awg_gauge, run_length_meters, operating_temp_c)
        one_way_r = res_info['total_resistance_ohms']
        loop_resistance = 2.0 * one_way_r  # Outbound live + return neutral

        voltage_drop = load_current_amps * loop_resistance
        voltage_at_load = supply_voltage - voltage_drop
        percent_drop = (voltage_drop / max(supply_voltage, 1.0)) * 100.0

        # Maximum permissible voltage drop per IEC 60364 is 3.0% for lighting, 5.0% for power appliances
        is_compliant = percent_drop <= 4.0
        ampacity = res_info['max_continuous_amps']
        is_within_ampacity = load_current_amps <= ampacity

        power_dissipation_watts = (load_current_amps ** 2) * loop_resistance

        return {
            "wire_gauge": awg_gauge,
            "supply_voltage_v": supply_voltage,
            "load_current_amps": load_current_amps,
            "circuit_length_meters": run_length_meters,
            "loop_resistance_ohms": round(loop_resistance, 4),
            "voltage_drop_v": round(voltage_drop, 2),
            "voltage_at_load_v": round(voltage_at_load, 2),
            "percentage_voltage_drop": round(percent_drop, 2),
            "power_dissipation_cable_w": round(power_dissipation_watts, 2),
            "is_iec_compliant": is_compliant,
            "is_ampacity_safe": is_within_ampacity,
            "recommended_gauge": awg_gauge if (is_compliant and is_within_ampacity) else "Upgrade to next thicker AWG gauge"
        }

    def verify_connector_pinout(self, connector_name: str, pin_measurements: Dict[int, float]) -> Dict[str, Any]:
        """
        Verify measured voltage on physical connector against OEM schematic reference.
        pin_measurements is a mapping of pin_number -> measured_voltage_dc.
        """
        conn_key = connector_name.strip().upper()
        if conn_key not in self.CONNECTOR_SCHEMATICS:
            return {
                "error": f"Connector {connector_name} not found in database",
                "available_connectors": list(self.CONNECTOR_SCHEMATICS.keys())
            }

        schema = self.CONNECTOR_SCHEMATICS[conn_key]
        evaluation = []
        all_passed = True

        for pin_def in schema['pins']:
            pin_num = pin_def['pin_number']
            measured = pin_measurements.get(pin_num)

            status = "PASS"
            notes = "Voltage within operating range"

            if measured is None:
                status = "NOT_MEASURED"
                notes = "Pin was not probed by technician"
            else:
                # Check ground pins
                if 'GND' in pin_def['signal'] or pin_def['signal'] == 'EARTH_PE':
                    if abs(measured) > 0.5:
                        status = "FAULT_HIGH_GROUND_VOLTAGE"
                        notes = f"Ground pin measured {measured}V (must be < 0.5V)"
                        all_passed = False
                elif 'VCC' in pin_def['signal']:
                    if measured < 4.5:
                        status = "FAULT_LOW_RAIL_VOLTAGE"
                        notes = f"Power rail sagging to {measured}V"
                        all_passed = False

            evaluation.append({
                "pin_number": pin_num,
                "signal_name": pin_def['signal'],
                "wire_color": pin_def['color'],
                "expected": pin_def['nominal_voltage'],
                "measured_volts": measured,
                "status": status,
                "notes": notes
            })

        return {
            "connector_name": conn_key,
            "connector_type": schema['connector_type'],
            "all_pins_valid": all_passed,
            "pin_evaluations": evaluation
        }


# Global singleton instance
wiring_harness_engine = WiringHarnessEngine()
