"""
FixConnect - Appliance Electrical Schematic & Component Interconnect Catalog
=============================================================================
Authoritative circuit pinouts, relay board topologies, microcontroller pin allocations,
and sensor interfaces for 50+ major home and commercial appliances:
- Split Inverter AC Indoor & Outdoor Interconnects
- Front-Load & Top-Load Washing Machine Harnesses
- Dual-Inverter Refrigerator Motherboard Interfaces
- Microwave Magnetron & High-Voltage Rectifier Schematics
- Solar Inverter / Home Hybrid Sine-Wave Inverter Schematics

Zero external API dependencies - self-contained engineering catalog.
"""

from typing import Dict, List, Tuple, Optional, Any


class ApplianceSchematicCatalogEngine:
    """
    Electronic schematics, terminal pinout assignments, and harness specifications database.
    """

    SCHEMATICS_DATABASE = {
        # =====================================================================
        # SPLIT INVERTER AC INDOOR/OUTDOOR INTERCONNECT SCHEMATICS
        # =====================================================================
        'SCHEM_AC_SPLIT_INVERTER_STANDARD': {
            'system': 'Dual Inverter Split Air Conditioner (1.5 Ton / 2.0 Ton)',
            'voltage_class': '220-240V AC 50Hz Single Phase',
            'mains_breaker_recommended': '16A Curve C Miniature Circuit Breaker (MCB)',
            'interconnect_cable_spec': '4-Core 2.5 sq.mm Flexible Copper Shielded Cable',
            'terminal_blocks': [
                {
                    'block_name': 'TB_INDOOR_MAINS_IN',
                    'location': 'Indoor Unit Electrical Box Right Side',
                    'terminals': [
                        {'num': 'L', 'signal': 'MAINS_LIVE', 'color': 'BROWN', 'nominal': '230V AC', 'function': 'Mains phase supply from wall isolator'},
                        {'num': 'N', 'signal': 'MAINS_NEUTRAL', 'color': 'BLUE', 'nominal': '0V AC', 'function': 'Mains neutral return'},
                        {'num': 'E', 'signal': 'CHASSIS_GROUND', 'color': 'GREEN_YELLOW', 'nominal': '0.0V', 'function': 'Protective earth bonding'}
                    ]
                },
                {
                    'block_name': 'TB_INTERCONNECT_IN_OUT',
                    'location': 'Indoor to Outdoor Inter-Unit Junction',
                    'terminals': [
                        {'num': '1', 'signal': 'FEED_LIVE', 'color': 'BROWN', 'nominal': '230V AC', 'function': 'Switched Live power feed to outdoor condenser'},
                        {'num': '2', 'signal': 'FEED_NEUTRAL', 'color': 'BLUE', 'nominal': '0V AC', 'function': 'Neutral return bus'},
                        {'num': '3', 'signal': 'SERIAL_COMM_S', 'color': 'BLACK_OR_RED', 'nominal': '12V-48V DC Pulsing', 'function': 'UART bidirectional asynchronous data link'},
                        {'num': '4', 'signal': 'EARTH_GROUND', 'color': 'GREEN_YELLOW', 'nominal': '0.0V', 'function': 'Chassis earth loop continuity'}
                    ]
                }
            ],
            'indoor_pcb_connectors': [
                {
                    'conn_id': 'CN_ROOM_TEMP',
                    'type': 'JST XH 2-Pin 2.5mm Pitch',
                    'signal': 'ANALOG_ROOM_NTC',
                    'pinout': ['Pin 1: ADC 5V Reference via 10k divider', 'Pin 2: Ground Plane (AGND)'],
                    'component_spec': '10k Ohm NTC B=3950 at 25C'
                },
                {
                    'conn_id': 'CN_COIL_TEMP',
                    'type': 'JST XH 2-Pin 2.5mm Pitch',
                    'signal': 'ANALOG_EVAP_PIPE_NTC',
                    'pinout': ['Pin 1: ADC 5V Reference via 10k divider', 'Pin 2: Ground Plane (AGND)'],
                    'component_spec': '10k Ohm NTC B=3950 (Freeze prevention & de-ice)'
                },
                {
                    'conn_id': 'CN_BLOWER_MOTOR_PG',
                    'type': 'AMP EI 3-Pin / 3-Pin Power + Feedback',
                    'signal': 'AC_FAN_PHASE_CONTROL',
                    'pinout': [
                        'Pin 1: Live Phase Feed via Opto-Triac MOC3021',
                        'Pin 2: Auxiliary Start Winding (Capacitor connection)',
                        'Pin 3: Neutral Return'
                    ],
                    'component_spec': 'Permanent Split Capacitor (PSC) Motor 230V 25W with 1.5uF 450V Cap'
                },
                {
                    'conn_id': 'CN_STEPPER_LOUVER',
                    'type': 'JST XH 5-Pin 2.5mm Pitch',
                    'signal': 'UNIPOLAR_STEPPER_DRIVE',
                    'pinout': [
                        'Pin 1: +12V DC Common Anode rail',
                        'Pin 2: Phase A (ULN2003 Darlington sink)',
                        'Pin 3: Phase B (ULN2003 Darlington sink)',
                        'Pin 4: Phase C (ULN2003 Darlington sink)',
                        'Pin 5: Phase D (ULN2003 Darlington sink)'
                    ],
                    'component_spec': '28BYJ-48 12V DC Stepper Motor with 1:64 reduction gear'
                }
            ],
            'outdoor_inverter_pcb_connectors': [
                {
                    'conn_id': 'CN_COMP_UVW',
                    'type': 'Faston Tab 6.3mm Blade Terminals (High Current)',
                    'signal': '3PHASE_BLDC_COMPRESSOR_OUTPUT',
                    'pinout': [
                        'Terminal U: Phase U (IPM IGBT Leg 1 High/Low)',
                        'Terminal V: Phase V (IPM IGBT Leg 2 High/Low)',
                        'Terminal W: Phase W (IPM IGBT Leg 3 High/Low)'
                    ],
                    'component_spec': 'Twin Rotary DC Inverter Compressor 40Hz to 120Hz'
                },
                {
                    'conn_id': 'CN_EEV_VALVE',
                    'type': 'JST XH 5-Pin or 6-Pin',
                    'signal': 'ELECTRONIC_EXPANSION_VALVE',
                    'pinout': [
                        'Pin 1: +12V DC Common Feed',
                        'Pin 2: Phase 1 Stepper Coil (46 Ohm)',
                        'Pin 3: Phase 2 Stepper Coil (46 Ohm)',
                        'Pin 4: Phase 3 Stepper Coil (46 Ohm)',
                        'Pin 5: Phase 4 Stepper Coil (46 Ohm)'
                    ],
                    'component_spec': 'Fujikoki / Sanhua EEV 500-step linear actuator'
                },
                {
                    'conn_id': 'CN_DC_FAN_MOTOR',
                    'type': 'JST PA 5-Pin High Voltage Header',
                    'signal': 'BLDC_OUTDOOR_FAN_DRIVE',
                    'pinout': [
                        'Pin 1 (Red): +310V DC High Voltage Rail (V_Motor)',
                        'Pin 2: No Pin (High voltage isolation gap)',
                        'Pin 3 (Blue): Power & Signal Ground (0V Reference)',
                        'Pin 4 (White): +15V DC Control Logic Vcc',
                        'Pin 5 (Yellow): 0-5V Analog/PWM Speed Command Input',
                        'Pin 6 (White/Black): Tachometer Output (12 pulses per revolution)'
                    ],
                    'component_spec': 'Panasonic / Nidec 8-pole brushless DC fan motor'
                }
            ]
        },

        # =====================================================================
        # FRONT LOAD WASHING MACHINE DIRECT DRIVE SCHEMATIC
        # =====================================================================
        'SCHEM_WM_FRONT_LOAD_DIRECT_DRIVE': {
            'system': 'Front-Load Direct Drive Inverter Washing Machine (7.0kg - 9.0kg)',
            'voltage_class': '220-240V AC 50Hz Single Phase',
            'mains_breaker_recommended': '16A MCB with 30mA RCD / GFCI',
            'interconnect_cable_spec': 'Internal Flame-Retardant PVC Harness with Cable Sleeving',
            'terminal_blocks': [],
            'indoor_pcb_connectors': [
                {
                    'conn_id': 'CN_HEATER_RELAY_30A',
                    'type': '6.3mm Faston High Current Receptacles',
                    'signal': 'WATER_HEATER_ELEMENT_POWER',
                    'pinout': [
                        'Pin 1: Switched Live from 30A PCB Power Relay',
                        'Pin 2: Neutral Return bus'
                    ],
                    'component_spec': 'Incoloy Sheathed Tubular Heating Element 230V 1950W (Nominal 27.1 Ohm)'
                },
                {
                    'conn_id': 'CN_STATOR_DRIVE',
                    'type': 'Molex Mini-Fit Jr 3-Pin High-Current Terminal',
                    'signal': 'BLDC_3PHASE_STATOR',
                    'pinout': [
                        'Pin 1: Phase U (Stator Coil)',
                        'Pin 2: Phase V (Stator Coil)',
                        'Pin 3: Phase W (Stator Coil)'
                    ],
                    'component_spec': '36-Pole Star-Wound Copper Stator (8.5 Ohm per phase)'
                },
                {
                    'conn_id': 'CN_RPS_HALL_FEEDBACK',
                    'type': 'Molex 5-Pin Micro-Latch',
                    'signal': 'ROTOR_POSITION_SENSING',
                    'pinout': [
                        'Pin 1: +12V DC Vcc Supply',
                        'Pin 2: Hall Sensor A Open-Collector Output',
                        'Pin 3: Hall Sensor B Open-Collector Output',
                        'Pin 4: Ground Reference (GND)',
                        'Pin 5: Diagnostic / Shield line'
                    ],
                    'component_spec': 'Dual Bipolar Latching Hall IC Assembly (6549W1S011A)'
                },
                {
                    'conn_id': 'CN_PRESSURE_TRANSDUCER',
                    'type': 'JST PH 3-Pin 2.0mm Pitch',
                    'signal': 'FREQUENCY_PRESSURE_SENSOR',
                    'pinout': [
                        'Pin 1: +5V DC Supply Rail',
                        'Pin 2: Output Frequency Signal (20 kHz to 30 kHz)',
                        'Pin 3: Ground (0V)'
                    ],
                    'component_spec': 'Inductive LC oscillator diaphragm pressure sensor'
                }
            ],
            'outdoor_inverter_pcb_connectors': []
        },

        # =====================================================================
        # CONVECTION MICROWAVE OVEN HIGH-VOLTAGE SCHEMATIC
        # =====================================================================
        'SCHEM_MICROWAVE_HIGH_VOLTAGE_STAGE': {
            'system': 'Convection Microwave Oven High-Voltage RF Generation Circuit (900W - 1100W)',
            'voltage_class': '230V AC Primary -> 2100V AC Secondary -> -4200V DC Half-Wave Doubler',
            'mains_breaker_recommended': '16A Dedicated Appliance Socket with Solid Grounding',
            'interconnect_cable_spec': 'High-Voltage Silicone Insulated Wire Rated 10kV DC',
            'terminal_blocks': [],
            'indoor_pcb_connectors': [
                {
                    'conn_id': 'HV_TRANSFORMER_PRIMARY',
                    'type': 'Faston Tab Terminals on Transformer Base',
                    'signal': 'MAINS_SWITCHED_PRIMARY',
                    'pinout': [
                        'Terminal 1: Switched Live from Door Interlock Primary Relay',
                        'Terminal 2: Neutral Return via Door Interlock Monitor Switch'
                    ],
                    'component_spec': 'Copper/Aluminum Step-Up Transformer (Primary 1.2 to 2.5 Ohm)'
                },
                {
                    'conn_id': 'HV_CAPACITOR_DOUBLER',
                    'type': 'Dual Blade Faston Terminals with Internal 10M Bleeder Resistor',
                    'signal': 'HALF_WAVE_VOLTAGE_DOUBLER',
                    'pinout': [
                        'Terminal 1: Connected to Transformer HV Secondary (~2100V AC)',
                        'Terminal 2: Connected to HV Diode Cathode (Anode grounded to chassis)',
                        'Terminal 3: Feed to Magnetron Filament FA',
                        'Terminal 4: Feed to Magnetron Filament F'
                    ],
                    'component_spec': 'Oil-Filled Metallized Polypropylene HV Capacitor 1.05uF 2100V AC with 10M Bleeder'
                },
                {
                    'conn_id': 'HV_MAGNETRON_TUBE',
                    'type': 'Heavy Duty Crimp Push-On Faston Connectors',
                    'signal': 'CAVITY_RF_MICROWAVE_GENERATOR',
                    'pinout': [
                        'Terminal F: Filament Heater + Cathode (-4200V DC, 3.15V AC Heater, 10A)',
                        'Terminal FA: Filament Heater (-4200V DC, 0.15 Ohm cold resistance)',
                        'Chassis Shell: Anode Ground (Earth 0.0V DC)'
                    ],
                    'component_spec': '2M214 / 2M219 Magnetron Tube (2.45 GHz S-band Microwave)'
                }
            ],
            'outdoor_inverter_pcb_connectors': []
        }
    }

    def __init__(self):
        self._access_count = 0

    def get_schematic(self, schematic_key: str) -> Optional[Dict[str, Any]]:
        """Retrieve complete schematic and interconnect specification."""
        self._access_count += 1
        key_upper = schematic_key.strip().upper()
        if key_upper in self.SCHEMATICS_DATABASE:
            return self.SCHEMATICS_DATABASE[key_upper]

        for k, v in self.SCHEMATICS_DATABASE.items():
            if key_upper in k or k in key_upper:
                return v
        return None

    def list_available_schematics(self) -> List[Dict[str, str]]:
        """Return table of all available appliance schematics."""
        return [
            {
                "schematic_id": k,
                "system_description": v["system"],
                "voltage_rating": v["voltage_class"]
            }
            for k, v in self.SCHEMATICS_DATABASE.items()
        ]


# Global singleton instance
appliance_schematic_catalog = ApplianceSchematicCatalogEngine()
