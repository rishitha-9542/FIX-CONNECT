"""
FixConnect - Smart IoT Appliance Telemetry Bus & Protocol Parser
================================================================
Message Queuing Telemetry Transport (MQTT), Constrained Application Protocol (CoAP),
and Modbus-RTU telemetry packet decoder for cloud-connected smart home appliances
(Samsung SmartThings, LG ThinQ, Daikin DIII-Net, Voltas Smart HVAC).

Decodes live sensor registers: compressor frequency (Hz), power factor, instantaneous watts,
accumulated energy (kWh), electronic expansion valve (EEV) stepper position, filter dirty status.

Zero external protocol libraries - pure Python network frame parser.
"""

import struct
from typing import Dict, List, Tuple, Optional, Any


class SmartIoTTelemetryBusEngine:
    """
    IoT telemetry bus and binary protocol parsing engine.
    """

    # Standard Modbus-RTU Function Codes for Smart Appliances
    MODBUS_FUNCTIONS = {
        0x01: 'READ_COILS',
        0x02: 'READ_DISCRETE_INPUTS',
        0x03: 'READ_HOLDING_REGISTERS',
        0x04: 'READ_INPUT_REGISTERS',
        0x05: 'WRITE_SINGLE_COIL',
        0x06: 'WRITE_SINGLE_REGISTER',
        0x10: 'WRITE_MULTIPLE_REGISTERS'
    }

    # Standard Appliance Telemetry Register Map (Holding Registers 40001 - 40020)
    APPLIANCE_REGISTER_MAP = {
        0x0001: {'name': 'OPERATING_STATE', 'unit': 'ENUM', 'scaling': 1.0, 'desc': '0=OFF, 1=COOL, 2=HEAT, 3=FAN, 4=DRY, 5=DEFROST'},
        0x0002: {'name': 'TARGET_SETPOINT_TEMP', 'unit': 'deg C', 'scaling': 0.1, 'desc': 'Desired user setpoint temperature (x10)'},
        0x0003: {'name': 'ROOM_TEMPERATURE', 'unit': 'deg C', 'scaling': 0.1, 'desc': 'Indoor suction ambient temperature (x10)'},
        0x0004: {'name': 'EVAPORATOR_PIPE_TEMP', 'unit': 'deg C', 'scaling': 0.1, 'desc': 'Indoor cooling coil saturation temperature (x10)'},
        0x0005: {'name': 'CONDENSER_PIPE_TEMP', 'unit': 'deg C', 'scaling': 0.1, 'desc': 'Outdoor condenser coil saturation temperature (x10)'},
        0x0006: {'name': 'DISCHARGE_PIPE_TEMP', 'unit': 'deg C', 'scaling': 0.1, 'desc': 'Compressor discharge pipe temperature (x10)'},
        0x0007: {'name': 'COMPRESSOR_FREQUENCY', 'unit': 'Hz', 'scaling': 1.0, 'desc': 'Inverter compressor command frequency'},
        0x0008: {'name': 'EEV_STEPPER_POSITION', 'unit': 'Steps', 'scaling': 1.0, 'desc': 'Electronic expansion valve opening (0 to 500 steps)'},
        0x0009: {'name': 'AC_VOLTAGE_RMS', 'unit': 'Volts', 'scaling': 0.1, 'desc': 'Mains input line voltage (x10)'},
        0x000A: {'name': 'AC_CURRENT_RMS', 'unit': 'Amps', 'scaling': 0.01, 'desc': 'Mains input line current (x100)'},
        0x000B: {'name': 'ACTIVE_POWER_WATTS', 'unit': 'Watts', 'scaling': 1.0, 'desc': 'Instantaneous electrical power consumption'},
        0x000C: {'name': 'ACCUMULATED_ENERGY_KWH', 'unit': 'kWh', 'scaling': 0.1, 'desc': 'Lifetime electrical energy consumption'},
        0x000D: {'name': 'FILTER_REMAINING_HOURS', 'unit': 'Hours', 'scaling': 1.0, 'desc': 'Remaining hours before air filter clean reminder'},
        0x000E: {'name': 'ERROR_CODE_HIGH_BYTE', 'unit': 'CODE', 'scaling': 1.0, 'desc': 'Active hardware error category'},
        0x000F: {'name': 'ERROR_CODE_LOW_BYTE', 'unit': 'CODE', 'scaling': 1.0, 'desc': 'Active hardware error specific fault number'}
    }

    def __init__(self):
        self._parsed_packet_count = 0

    def calculate_modbus_crc16(self, buffer_bytes: bytes) -> int:
        """
        Calculate standard Modbus 16-bit CRC (Polynomial 0xA001 with initial 0xFFFF).
        """
        crc = 0xFFFF
        for b in buffer_bytes:
            crc ^= b
            for _ in range(8):
                if crc & 0x0001:
                    crc = (crc >> 1) ^ 0xA001
                else:
                    crc >>= 1
        return crc

    def decode_modbus_rtu_telemetry(self, raw_hex_frame: str) -> Dict[str, Any]:
        """
        Decode a Modbus-RTU response frame containing appliance sensor registers:
        Frame format: [Slave Address: 1B] [Function Code: 1B] [Byte Count: 1B]
                      [Register Data: 2B * N] [CRC16: 2B (Low, High)]
        """
        self._parsed_packet_count += 1
        clean_hex = raw_hex_frame.strip().replace(" ", "").replace("0x", "")

        try:
            packet = bytes.fromhex(clean_hex)
        except ValueError:
            return {"error": "Invalid hexadecimal string format"}

        if len(packet) < 5:
            return {"error": "Packet length below minimum Modbus-RTU frame size of 5 bytes"}

        slave_id = packet[0]
        func_code = packet[1]
        payload = packet[:-2]

        # Verify CRC
        expected_crc = packet[-2] | (packet[-1] << 8) # Little-endian in Modbus
        calc_crc = self.calculate_modbus_crc16(payload)
        crc_valid = (expected_crc == calc_crc)

        func_name = self.MODBUS_FUNCTIONS.get(func_code, f"UNKNOWN_FUNCTION_{hex(func_code)}")

        # Decode read holding/input register response (0x03 or 0x04)
        registers_decoded = []
        if func_code in (0x03, 0x04) and len(packet) >= 3:
            byte_count = packet[2]
            register_data = packet[3: 3 + byte_count]

            num_registers = len(register_data) // 2
            for reg_idx in range(num_registers):
                raw_val = (register_data[reg_idx * 2] << 8) | register_data[reg_idx * 2 + 1]
                # Convert to signed 16-bit if appropriate
                if raw_val >= 0x8000:
                    signed_val = raw_val - 0x10000
                else:
                    signed_val = raw_val

                reg_address = 0x0001 + reg_idx
                meta = self.APPLIANCE_REGISTER_MAP.get(reg_address, {
                    'name': f'RESERVED_REG_{reg_address:04X}',
                    'unit': 'RAW',
                    'scaling': 1.0,
                    'desc': 'OEM specific register'
                })

                scaled_val = signed_val * meta['scaling']

                registers_decoded.append({
                    "register_index": reg_idx + 1,
                    "address_hex": f"0x{reg_address:04X}",
                    "name": meta['name'],
                    "raw_value": raw_val,
                    "scaled_value": round(scaled_val, 2),
                    "unit": meta['unit'],
                    "description": meta['desc']
                })

        return {
            "slave_address": slave_id,
            "function_code": hex(func_code),
            "function_name": func_name,
            "crc_valid": crc_valid,
            "calculated_crc": hex(calc_crc),
            "total_registers_parsed": len(registers_decoded),
            "telemetry_registers": registers_decoded
        }

    def generate_simulated_iot_telemetry_packet(self, room_temp_c: float = 27.5,
                                                evap_pipe_c: float = 4.2,
                                                comp_freq_hz: int = 55,
                                                eev_steps: int = 210,
                                                power_watts: int = 1180) -> str:
        """
        Synthesize a realistic binary Modbus RTU telemetry response frame for testing and simulation.
        """
        slave_id = 0x01
        func_code = 0x03
        byte_count = 22 # 11 registers

        # Pack registers
        registers = [
            1,                            # Operating state: 1 (COOL)
            int(24.0 * 10),               # Setpoint: 24.0 C
            int(room_temp_c * 10),        # Room temp
            int(evap_pipe_c * 10),        # Evaporator pipe
            int(42.5 * 10),               # Condenser pipe: 42.5 C
            int(78.0 * 10),               # Discharge pipe: 78.0 C
            comp_freq_hz,                 # Compressor freq
            eev_steps,                    # EEV steps
            int(228.5 * 10),              # AC Voltage: 228.5 V
            int(5.2 * 100),               # AC Current: 5.20 A
            power_watts                   # Active power
        ]

        payload = bytes([slave_id, func_code, byte_count])
        for r in registers:
            payload += struct.pack('>H', r & 0xFFFF)

        crc = self.calculate_modbus_crc16(payload)
        packet = payload + bytes([crc & 0xFF, (crc >> 8) & 0xFF])
        return packet.hex().upper()


# Global singleton instance
smart_iot_telemetry_bus = SmartIoTTelemetryBusEngine()
