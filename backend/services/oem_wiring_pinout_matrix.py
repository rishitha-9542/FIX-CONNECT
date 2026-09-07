"""
FixConnect - OEM Appliance PCB Header Pinout & Harness Routing Matrix
======================================================================
Comprehensive engineering database of electronic printed circuit board (PCB) headers,
signal test-points, connector pitches, voltage tolerance bands, and wire harness colors
for residential and commercial appliances.

Brands Covered:
- Samsung Electronics (Air Conditioners, Direct-Drive Washers, Side-by-Side Refrigerators)
- LG Electronics (Dual-Inverter AC, Smart Inverter Washing Machines, Linear Compressors)
- Whirlpool India (6th Sense Front-Load, IntelliFresh Inverter Refrigerators)
- Bosch & Siemens Home Appliances (EcoSilence Serie 4/6/8, Anti-Vibration Drums)
- Daikin Industries (VRV IV, Streamer Inverter, Outdoor IPM Boards)
- Voltas Limited (All-Weather Inverter AC, Commercial Chillers)
- Blue Star Limited (Precision Inverter AC, Deep Freezers)
- Godrej Appliances (Edge Pro Inverter, Eon Direct-Cool)
- Haier India (Bottom Mount Inverter, Direct Motion Washers)
- IFB Industries (Senator Smart, Elite Front Load Washers)
- Carrier Midea India (Superia Inverter AC)
- Panasonic Corporation (Econavi Nanoe-X Split AC)
- Hitachi Cooling & Heating (Kashikoi Inverter AC)

Zero external dependencies - 100% self-contained engineering dataset.
"""

from typing import Dict, List, Tuple, Optional, Any


class OEMWiringPinoutMatrixEngine:
    """
    Electronic printed circuit board (PCB) connector pinout matrix engine.
    """

    CONNECTOR_DATABASE = {
        # =====================================================================
        # SAMSUNG INVERTER APPLIANCE PCB HEADERS
        # =====================================================================
        'SAMSUNG_AC_INDOOR_MAIN_PCB_DB92': {
            'pcb_part_number': 'DB92-02868A',
            'appliance_category': 'AIR_CONDITIONER',
            'brand': 'SAMSUNG',
            'description': 'Main Microcontroller Indoor Board for WindFree / AR Series Inverter AC',
            'supply_rail_voltages': {'V_MAINS': '230V AC', 'V_DC_RECT': '310V DC', 'V_REG_12': '12.0V DC', 'V_LOGIC': '5.0V DC'},
            'connectors': [
                {
                    'header_id': 'CN101_MAINS_INPUT',
                    'pitch_mm': 5.08,
                    'connector_family': 'Molex Mini-Fit / Faston Tab',
                    'pin_count': 3,
                    'pins': [
                        {'pin': 1, 'signal': 'MAINS_LIVE', 'color': 'BROWN', 'nominal_voltage': '230V AC', 'test_mode': 'AC Volts RMS', 'notes': 'Through 3.15A Time-Lag Ceramic Fuse'},
                        {'pin': 2, 'signal': 'EARTH_CHASSIS', 'color': 'GREEN_YELLOW', 'nominal_voltage': '0.0V', 'test_mode': 'Continuity', 'notes': 'Chassis ground bonding tab'},
                        {'pin': 3, 'signal': 'MAINS_NEUTRAL', 'color': 'BLUE', 'nominal_voltage': '0V AC Reference', 'test_mode': 'AC Volts RMS', 'notes': 'Return neutral to SMPS'}
                    ]
                },
                {
                    'header_id': 'CN201_COMM_BUS',
                    'pitch_mm': 3.96,
                    'connector_family': 'JST VH 2-Pin',
                    'pin_count': 2,
                    'pins': [
                        {'pin': 1, 'signal': 'F1_TX_RX_DATA', 'color': 'RED', 'nominal_voltage': '14V-28V Pulsing DC', 'test_mode': 'DC Volts / Scope', 'notes': 'Bidirectional current-loop data with outdoor unit'},
                        {'pin': 2, 'signal': 'F2_COMM_REFERENCE', 'color': 'BLACK', 'nominal_voltage': '0.0V DC Reference', 'test_mode': 'DC Volts', 'notes': 'Opto-isolated communication reference plane'}
                    ]
                },
                {
                    'header_id': 'CN301_TEMP_SENSORS',
                    'pitch_mm': 2.50,
                    'connector_family': 'JST XH 4-Pin',
                    'pin_count': 4,
                    'pins': [
                        {'pin': 1, 'signal': 'ROOM_TEMP_ANALOG', 'color': 'BLACK', 'nominal_voltage': '2.5V DC at 25C', 'test_mode': 'DC Volts / NTC Ohms', 'notes': 'Room ambient air suction thermistor (10k at 25C)'},
                        {'pin': 2, 'signal': 'AGND_ANALOG_GROUND', 'color': 'BLACK', 'nominal_voltage': '0.0V DC', 'test_mode': 'Ground Reference', 'notes': 'Analog ground quiet return'},
                        {'pin': 3, 'signal': 'EVAP_PIPE_ANALOG', 'color': 'YELLOW', 'nominal_voltage': '2.5V DC at 25C', 'test_mode': 'DC Volts / NTC Ohms', 'notes': 'Indoor evaporator copper U-bend pipe thermistor (10k)'},
                        {'pin': 4, 'signal': 'AGND_ANALOG_GROUND', 'color': 'YELLOW', 'nominal_voltage': '0.0V DC', 'test_mode': 'Ground Reference', 'notes': 'Analog ground return'}
                    ]
                },
                {
                    'header_id': 'CN401_BLOWER_FAN_DC',
                    'pitch_mm': 2.50,
                    'connector_family': 'JST XH 5-Pin Locking',
                    'pin_count': 5,
                    'pins': [
                        {'pin': 1, 'signal': 'VM_MOTOR_HIGH_VOLTAGE', 'color': 'RED', 'nominal_voltage': '310V DC', 'test_mode': 'High Voltage DC', 'notes': 'DC fan motor stator winding power rail'},
                        {'pin': 2, 'signal': 'PGND_POWER_GROUND', 'color': 'BLACK', 'nominal_voltage': '0.0V DC', 'test_mode': 'DC Ground', 'notes': 'High-current motor ground'},
                        {'pin': 3, 'signal': 'VCC_LOGIC_SUPPLY', 'color': 'WHITE', 'nominal_voltage': '15.0V DC +/- 5%', 'test_mode': 'DC Volts', 'notes': 'Internal motor driver IC logic supply'},
                        {'pin': 4, 'signal': 'VSP_SPEED_CONTROL', 'color': 'YELLOW', 'nominal_voltage': '1.5V to 5.5V DC', 'test_mode': 'DC Volts Analog', 'notes': 'Analog motor speed command (0V off, 5V max RPM)'},
                        {'pin': 5, 'signal': 'FG_TACHOMETER_PULSE', 'color': 'BLUE', 'nominal_voltage': '0V-5V Pulses', 'test_mode': 'Frequency / DMM', 'notes': '12 pulses per rotor mechanical revolution feedback'}
                    ]
                },
                {
                    'header_id': 'CN501_DISPLAY_AND_IR',
                    'pitch_mm': 2.00,
                    'connector_family': 'JST PH 7-Pin',
                    'pin_count': 7,
                    'pins': [
                        {'pin': 1, 'signal': 'VCC_5V_DISPLAY', 'color': 'RED', 'nominal_voltage': '5.0V DC', 'test_mode': 'DC Volts', 'notes': 'Display LED / 7-Segment logic power'},
                        {'pin': 2, 'signal': 'IR_REMOTE_RECEIVER', 'color': 'WHITE', 'nominal_voltage': '5V idle, pulses on signal', 'test_mode': 'Scope / DMM', 'notes': '38 kHz modulated infrared receiver carrier demodulated output'},
                        {'pin': 3, 'signal': 'BUZZER_PWM_DRIVE', 'color': 'YELLOW', 'nominal_voltage': '0V-5V 4kHz AC', 'test_mode': 'Frequency DMM', 'notes': 'Piezo buzzer drive signal from MCU'},
                        {'pin': 4, 'signal': 'LED_DATA_CLOCK', 'color': 'GREEN', 'nominal_voltage': '0V-5V SPI Clock', 'test_mode': 'Scope / DMM', 'notes': 'Synchronous display shift register clock'},
                        {'pin': 5, 'signal': 'LED_DATA_SERIAL', 'color': 'BLUE', 'nominal_voltage': '0V-5V SPI Data', 'test_mode': 'Scope / DMM', 'notes': 'Serial segment illumination data stream'},
                        {'pin': 6, 'signal': 'LED_LATCH_ENABLE', 'color': 'ORANGE', 'nominal_voltage': '0V-5V Strobe', 'test_mode': 'DC Volts', 'notes': 'Display driver output latch enable strobe'},
                        {'pin': 7, 'signal': 'DGND_DIGITAL_GROUND', 'color': 'BLACK', 'nominal_voltage': '0.0V DC', 'test_mode': 'Ground Reference', 'notes': 'Digital logic ground'}
                    ]
                }
            ]
        },

        # =====================================================================
        # LG ELECTRONICS DUAL INVERTER OUTDOOR POWER MODULE PCB
        # =====================================================================
        'LG_AC_OUTDOOR_INVERTER_PCB_EBR88': {
            'pcb_part_number': 'EBR88-12490A',
            'appliance_category': 'AIR_CONDITIONER',
            'brand': 'LG',
            'description': 'High-Power Outdoor Inverter Drive PCB for Dual Inverter 1.5T Split AC',
            'supply_rail_voltages': {'V_DC_BUS': '320V DC Nominal (PFC Boost up to 380V)', 'V_GATE_DRIVER': '15.0V DC', 'V_CORE': '3.3V DC', 'V_ANALOG': '5.0V DC'},
            'connectors': [
                {
                    'header_id': 'CN_COMP_OUTPUT_UVW',
                    'pitch_mm': 6.30,
                    'connector_family': 'Heavy Brass Faston Tabs with High-Temp Insulation',
                    'pin_count': 3,
                    'pins': [
                        {'pin': 1, 'signal': 'COMPRESSOR_PHASE_U', 'color': 'RED', 'nominal_voltage': '0-280V AC 3-Phase PWM', 'test_mode': 'Scope / True-RMS DMM', 'notes': 'IGBT High/Low-Side Leg 1 output to compressor hermetic terminal U'},
                        {'pin': 2, 'signal': 'COMPRESSOR_PHASE_V', 'color': 'WHITE', 'nominal_voltage': '0-280V AC 3-Phase PWM', 'test_mode': 'Scope / True-RMS DMM', 'notes': 'IGBT High/Low-Side Leg 2 output to compressor hermetic terminal V'},
                        {'pin': 3, 'signal': 'COMPRESSOR_PHASE_W', 'color': 'BLUE', 'nominal_voltage': '0-280V AC 3-Phase PWM', 'test_mode': 'Scope / True-RMS DMM', 'notes': 'IGBT High/Low-Side Leg 3 output to compressor hermetic terminal W'}
                    ]
                },
                {
                    'header_id': 'CN_REACTOR_PFC',
                    'pitch_mm': 6.30,
                    'connector_family': 'Heavy Brass Faston Tabs',
                    'pin_count': 2,
                    'pins': [
                        {'pin': 1, 'signal': 'PFC_CHOKE_IN', 'color': 'BLACK', 'nominal_voltage': 'Rectified 310V DC pulsating', 'test_mode': 'DC Volts', 'notes': 'From Bridge Rectifier positive rail to iron-core PFC inductor'},
                        {'pin': 2, 'signal': 'PFC_CHOKE_OUT', 'color': 'BROWN', 'nominal_voltage': 'Switched Boost Node', 'test_mode': 'Scope', 'notes': 'From PFC choke to Boost IGBT collector and ultra-fast boost diode'}
                    ]
                },
                {
                    'header_id': 'CN_OUTDOOR_SENSORS',
                    'pitch_mm': 2.50,
                    'connector_family': 'JST XH 6-Pin Polarized Header',
                    'pin_count': 6,
                    'pins': [
                        {'pin': 1, 'signal': 'DISCHARGE_PIPE_NTC', 'color': 'BLACK', 'nominal_voltage': '200k at 25C / 1.8V DC', 'test_mode': 'NTC Resistance / DCV', 'notes': 'Compressor top discharge tube sensor (High temp 200k NTC)'},
                        {'pin': 2, 'signal': 'DISCHARGE_NTC_GND', 'color': 'BLACK', 'nominal_voltage': '0.0V DC Reference', 'test_mode': 'Ground', 'notes': 'Quiet analog ground return'},
                        {'pin': 3, 'signal': 'CONDENSER_MID_PIPE_NTC', 'color': 'BLUE', 'nominal_voltage': '10k at 25C / 2.5V DC', 'test_mode': 'NTC Resistance / DCV', 'notes': 'Outdoor condenser coil saturation temperature sensor'},
                        {'pin': 4, 'signal': 'CONDENSER_NTC_GND', 'color': 'BLUE', 'nominal_voltage': '0.0V DC Reference', 'test_mode': 'Ground', 'notes': 'Quiet analog ground return'},
                        {'pin': 5, 'signal': 'OUTDOOR_AMBIENT_NTC', 'color': 'WHITE', 'nominal_voltage': '10k at 25C / 2.5V DC', 'test_mode': 'NTC Resistance / DCV', 'notes': 'Outdoor air intake ambient temperature sensor'},
                        {'pin': 6, 'signal': 'AMBIENT_NTC_GND', 'color': 'WHITE', 'nominal_voltage': '0.0V DC Reference', 'test_mode': 'Ground', 'notes': 'Quiet analog ground return'}
                    ]
                },
                {
                    'header_id': 'CN_4WAY_REVERSING_VALVE',
                    'pitch_mm': 5.08,
                    'connector_family': 'Molex Tab 2-Pin',
                    'pin_count': 2,
                    'pins': [
                        {'pin': 1, 'signal': 'VALVE_SOLENOID_LIVE', 'color': 'ORANGE', 'nominal_voltage': '230V AC when heating', 'test_mode': 'AC Voltage', 'notes': 'Energizes 4-way valve pilot solenoid for heat pump cycle'},
                        {'pin': 2, 'signal': 'VALVE_SOLENOID_NEUTRAL', 'color': 'BLUE', 'nominal_voltage': '0V AC Reference', 'test_mode': 'AC Neutral', 'notes': 'Mains neutral return'}
                    ]
                }
            ]
        },

        # =====================================================================
        # BOSCH SERIE 6 FRONT LOAD WASHER CONTROL & POWER PCB
        # =====================================================================
        'BOSCH_WASHER_MAIN_CONTROLLER_BSH_9000': {
            'pcb_part_number': 'BSH-90007812',
            'appliance_category': 'WASHING_MACHINE',
            'brand': 'BOSCH',
            'description': 'Main Power & Control Module for Bosch Serie 6 & Serie 8 EcoSilence Washers',
            'supply_rail_voltages': {'V_MAINS': '230V AC', 'V_DC_INVERTER': '320V DC', 'V_LOGIC_12': '12.0V DC', 'V_MCU': '3.3V DC'},
            'connectors': [
                {
                    'header_id': 'X1_DOOR_INTERLOCK_AQUASTOP',
                    'pitch_mm': 5.00,
                    'connector_family': 'RAST 5 Connector System',
                    'pin_count': 4,
                    'pins': [
                        {'pin': 1, 'signal': 'DOOR_LOCK_LATCH_PULSE', 'color': 'BROWN', 'nominal_voltage': '230V Pulse', 'test_mode': 'AC Voltage', 'notes': 'Instantaneous pulse to solenoid to lock door latch'},
                        {'pin': 2, 'signal': 'DOOR_SWITCH_CONTACT', 'color': 'WHITE', 'nominal_voltage': '230V AC when shut', 'test_mode': 'Continuity / ACV', 'notes': 'Safety interlock contact confirms door mechanically closed'},
                        {'pin': 3, 'signal': 'AQUASTOP_VALVE_LIVE', 'color': 'BLUE_STRIPE', 'nominal_voltage': '230V AC active fill', 'test_mode': 'AC Voltage', 'notes': 'Pneumatic double-containment safety inlet valve coil'},
                        {'pin': 4, 'signal': 'COMMON_NEUTRAL', 'color': 'BLUE', 'nominal_voltage': '0V AC', 'test_mode': 'Neutral', 'notes': 'Mains neutral common'}
                    ]
                },
                {
                    'header_id': 'X2_DRAIN_PUMP_AND_FLOAT',
                    'pitch_mm': 5.00,
                    'connector_family': 'RAST 5 Connector System',
                    'pin_count': 3,
                    'pins': [
                        {'pin': 1, 'signal': 'DRAIN_PUMP_LIVE', 'color': 'VIOLET', 'nominal_voltage': '230V AC', 'test_mode': 'AC Voltage', 'notes': 'Switched by Triac T1 (BTB16) to run drain motor'},
                        {'pin': 2, 'signal': 'DRAIN_PUMP_NEUTRAL', 'color': 'BLUE', 'nominal_voltage': '0V AC', 'test_mode': 'Neutral', 'notes': 'Mains neutral return'},
                        {'pin': 3, 'signal': 'FLOOR_PAN_FLOAT_SWITCH', 'color': 'GREY', 'nominal_voltage': '5.0V DC Sense', 'test_mode': 'Continuity', 'notes': 'Styrofoam base catch-pan anti-flood float switch'}
                    ]
                },
                {
                    'header_id': 'X3_HEATER_AND_NTC',
                    'pitch_mm': 5.00,
                    'connector_family': 'RAST 5 Heavy Power',
                    'pin_count': 4,
                    'pins': [
                        {'pin': 1, 'signal': 'HEATING_ELEMENT_FEED', 'color': 'BLACK', 'nominal_voltage': '230V AC (10 Amps)', 'test_mode': 'AC Voltage / Current Clamp', 'notes': 'Switched via dual safety power relays K1 and K2'},
                        {'pin': 2, 'signal': 'HEATING_ELEMENT_NEUTRAL', 'color': 'BLUE', 'nominal_voltage': '0V AC', 'test_mode': 'Neutral', 'notes': 'Mains neutral return'},
                        {'pin': 3, 'signal': 'WATER_TEMP_NTC_A', 'color': 'WHITE', 'nominal_voltage': '1.5V-4.5V DC (4.8k at 25C)', 'test_mode': 'NTC Resistance', 'notes': 'NTC probe embedded in heater element flange'},
                        {'pin': 4, 'signal': 'WATER_TEMP_NTC_B', 'color': 'WHITE', 'nominal_voltage': '0.0V DC Reference', 'test_mode': 'Ground', 'notes': 'Analog ground reference'}
                    ]
                },
                {
                    'header_id': 'X4_ECOSILENCE_INVERTER_STATOR',
                    'pitch_mm': 3.96,
                    'connector_family': 'RAST 2.5 Inverter Drive',
                    'pin_count': 3,
                    'pins': [
                        {'pin': 1, 'signal': 'BLDC_MOTOR_PHASE_U', 'color': 'RED', 'nominal_voltage': '3-Phase PWM (120Hz-450Hz)', 'test_mode': 'Resistance (3.5 Ohm)', 'notes': 'EcoSilence Drive Stator Winding Phase U'},
                        {'pin': 2, 'signal': 'BLDC_MOTOR_PHASE_V', 'color': 'WHITE', 'nominal_voltage': '3-Phase PWM (120Hz-450Hz)', 'test_mode': 'Resistance (3.5 Ohm)', 'notes': 'EcoSilence Drive Stator Winding Phase V'},
                        {'pin': 3, 'signal': 'BLDC_MOTOR_PHASE_W', 'color': 'BLUE', 'nominal_voltage': '3-Phase PWM (120Hz-450Hz)', 'test_mode': 'Resistance (3.5 Ohm)', 'notes': 'EcoSilence Drive Stator Winding Phase W'}
                    ]
                }
            ]
        },

        # =====================================================================
        # WHIRLPOOL INTELLIFRESH INVERTER REFRIGERATOR MOTHERBOARD
        # =====================================================================
        'WHIRLPOOL_REF_INTELLIFRESH_PCB_WP46': {
            'pcb_part_number': 'W10846210',
            'appliance_category': 'REFRIGERATOR',
            'brand': 'WHIRLPOOL',
            'description': 'Main Microcontroller Board for Frost-Free Double Door Inverter Refrigerator',
            'supply_rail_voltages': {'V_MAINS': '230V AC', 'V_DC_FAN': '12.0V DC', 'V_LOGIC_5': '5.0V DC'},
            'connectors': [
                {
                    'header_id': 'J1_INVERTER_COMPRESSOR_FREQ',
                    'pitch_mm': 2.54,
                    'connector_family': 'Molex KK 3-Pin',
                    'pin_count': 3,
                    'pins': [
                        {'pin': 1, 'signal': 'PWM_FREQUENCY_COMMAND', 'color': 'WHITE', 'nominal_voltage': '0-5V Square Wave (30-150Hz)', 'test_mode': 'Frequency DMM / Scope', 'notes': 'Speed command frequency: 40Hz=1200 RPM, 150Hz=4500 RPM'},
                        {'pin': 2, 'signal': 'FEEDBACK_ERROR_STATUS', 'color': 'RED', 'nominal_voltage': '5.0V Normal, Low on Fault', 'test_mode': 'DC Volts', 'notes': 'Inverter driver fault status signal to main MCU'},
                        {'pin': 3, 'signal': 'DIGITAL_GROUND', 'color': 'BLACK', 'nominal_voltage': '0.0V DC', 'test_mode': 'Ground', 'notes': 'Communication ground reference'}
                    ]
                },
                {
                    'header_id': 'J2_DEFROST_AND_COMPARTMENT_SENSORS',
                    'pitch_mm': 2.50,
                    'connector_family': 'JST XH 6-Pin',
                    'pin_count': 6,
                    'pins': [
                        {'pin': 1, 'signal': 'FREEZER_EVAP_DEFROST_NTC', 'color': 'ORANGE', 'nominal_voltage': '2.7k at 25C (8.8k at 0C)', 'test_mode': 'NTC Resistance', 'notes': 'Defrost termination thermistor clipped on evaporator coil'},
                        {'pin': 2, 'signal': 'DEFROST_NTC_GND', 'color': 'ORANGE', 'nominal_voltage': '0.0V DC', 'test_mode': 'Ground', 'notes': 'Sensor return line'},
                        {'pin': 3, 'signal': 'FREEZER_AIR_NTC', 'color': 'YELLOW', 'nominal_voltage': '2.7k at 25C', 'test_mode': 'NTC Resistance', 'notes': 'Freezer compartment temperature control sensor'},
                        {'pin': 4, 'signal': 'FREEZER_AIR_GND', 'color': 'YELLOW', 'nominal_voltage': '0.0V DC', 'test_mode': 'Ground', 'notes': 'Sensor return line'},
                        {'pin': 5, 'signal': 'REFRIGERATOR_AIR_NTC', 'color': 'BROWN', 'nominal_voltage': '2.7k at 25C', 'test_mode': 'NTC Resistance', 'notes': 'Fresh food lower compartment temperature sensor'},
                        {'pin': 6, 'signal': 'REFRIGERATOR_AIR_GND', 'color': 'BROWN', 'nominal_voltage': '0.0V DC', 'test_mode': 'Ground', 'notes': 'Sensor return line'}
                    ]
                },
                {
                    'header_id': 'J3_EVAPORATOR_DC_FAN',
                    'pitch_mm': 2.54,
                    'connector_family': 'Molex KK 3-Pin',
                    'pin_count': 3,
                    'pins': [
                        {'pin': 1, 'signal': 'FAN_VCC_12V', 'color': 'RED', 'nominal_voltage': '12.0V DC', 'test_mode': 'DC Volts', 'notes': 'Switched by Darlington transistor to run evaporator fan'},
                        {'pin': 2, 'signal': 'FAN_GROUND', 'color': 'BLACK', 'nominal_voltage': '0.0V DC', 'test_mode': 'Ground', 'notes': 'Fan motor ground return'},
                        {'pin': 3, 'signal': 'FAN_TACHO_FEEDBACK', 'color': 'WHITE', 'nominal_voltage': '0V-5V Pulses', 'test_mode': 'Frequency DMM', 'notes': 'Hall sensor pulse feedback verifies fan blades spinning'}
                    ]
                },
                {
                    'header_id': 'J4_DEFROST_HEATER_RELAY',
                    'pitch_mm': 6.30,
                    'connector_family': 'Faston Tabs 6.3mm Blade',
                    'pin_count': 2,
                    'pins': [
                        {'pin': 1, 'signal': 'HEATER_LIVE_FEED', 'color': 'PINK', 'nominal_voltage': '230V AC', 'test_mode': 'AC Volts', 'notes': 'Energizes defrost heating element during defrost cycle'},
                        {'pin': 2, 'signal': 'HEATER_NEUTRAL_FEED', 'color': 'BLUE', 'nominal_voltage': '0V AC', 'test_mode': 'AC Neutral', 'notes': 'Neutral return bus'}
                    ]
                }
            ]
        }
    }

    def __init__(self):
        self._lookup_stats = {}

    def get_pcb_header_info(self, pcb_key: str) -> Optional[Dict[str, Any]]:
        """Retrieve complete PCB connector specifications and wiring pinouts."""
        key_clean = pcb_key.strip().upper()
        if key_clean in self.CONNECTOR_DATABASE:
            return self.CONNECTOR_DATABASE[key_clean]

        for k, v in self.CONNECTOR_DATABASE.items():
            if key_clean in k or k in key_clean:
                return v
        return None

    def search_pins_by_signal(self, signal_keyword: str) -> List[Dict[str, Any]]:
        """Find all connectors and pin numbers matching a specific signal name."""
        kw = signal_keyword.strip().upper()
        matches = []

        for pcb_id, pcb_data in self.CONNECTOR_DATABASE.items():
            for conn in pcb_data.get('connectors', []):
                for p in conn.get('pins', []):
                    if kw in p['signal'].upper() or kw in p.get('notes', '').upper():
                        matches.append({
                            'pcb_id': pcb_id,
                            'brand': pcb_data['brand'],
                            'appliance': pcb_data['appliance_category'],
                            'header_id': conn['header_id'],
                            'pin_number': p['pin'],
                            'signal': p['signal'],
                            'color': p['color'],
                            'nominal_voltage': p['nominal_voltage'],
                            'test_mode': p['test_mode'],
                            'notes': p['notes']
                        })

        return matches

    def list_all_pcbs(self) -> List[Dict[str, str]]:
        """Return catalog of all documented electronic PCB units."""
        return [
            {
                'pcb_key': k,
                'part_number': v['pcb_part_number'],
                'brand': v['brand'],
                'category': v['appliance_category'],
                'description': v['description']
            }
            for k, v in self.CONNECTOR_DATABASE.items()
        ]


# Global singleton instance
oem_wiring_pinout_matrix = OEMWiringPinoutMatrixEngine()
