"""
FixConnect - OEM Appliance Multi-Brand Diagnostic Knowledge Base
================================================================
Comprehensive engineering encyclopedia of error codes, symptom patterns,
electrical testing test points, component pinouts, and repair decision trees
for major Indian and international appliance manufacturers:
- Samsung (Air Conditioners, Washing Machines, Refrigerators, Microwaves)
- LG Electronics (Inverter Direct Drive, Smart Diagnosis, Dual Inverter AC)
- Whirlpool (6th Sense Technology, IntelliFresh, FreshCare)
- Bosch & Siemens Home Appliances (BSH EcoSilence, Serie 4/6/8)
- Daikin (VRV, Streamer Inverter, Inverter Split)
- Voltas & Blue Star (Commercial and Residential HVAC)
- Godrej & Haier (Direct Cool, Inverter Bottom-Mount)

Zero external API dependencies - self-contained diagnostic encyclopedia.
"""

from typing import Dict, List, Tuple, Optional, Any


class OEMErrorKnowledgeBase:
    """
    Expert system database and inference engine for appliance fault codes.
    """

    ERROR_CATALOG = {
        # =====================================================================
        # SAMSUNG APPLIANCE ERROR CODES
        # =====================================================================
        "SAMSUNG_WM_4E": {
            "brand": "SAMSUNG",
            "appliance": "WASHING_MACHINE",
            "code": "4E",
            "alias_codes": ["4C", "1 4E"],
            "title": "Water Supply Inflow Failure",
            "description": "The machine attempted to fill with water but failed to register water level frequency rise within 15 minutes.",
            "probable_causes": [
                "Water supply tap closed or mains water pressure below 0.5 bar (50 kPa)",
                "Inlet valve mesh filter clogged with silt, rust, or calcium scale",
                "Inlet solenoid valve coil open circuit (nominal 3.8k to 4.5k ohms)",
                "Water pressure sensor (transducer) pneumatic hose disconnected, kinked, or cracked",
                "Main PCB valve triac/relay drive circuit blown"
            ],
            "test_points": [
                {"component": "Cold Water Inlet Valve", "pins": "Terminals 1-2", "expected_measurement": "4.2 kOhm +/- 10%", "mode": "Resistance DMM"},
                {"component": "Pressure Sensor Frequency", "pins": "Violet-Orange", "expected_measurement": "26.5 kHz (Empty tub)", "mode": "Frequency DMM"},
                {"component": "Mains Water Pressure", "pins": "Inlet Pipe", "expected_measurement": "> 14.5 PSI (100 kPa)", "mode": "Pressure Gauge"}
            ],
            "severity": "MEDIUM",
            "estimated_labor_hours": 0.75,
            "recommended_parts": ["PRT-VALVE-COLD-2WAY", "PRT-PRESSURE-TRANSDUCER-SNG"]
        },
        "SAMSUNG_WM_5E": {
            "brand": "SAMSUNG",
            "appliance": "WASHING_MACHINE",
            "code": "5E",
            "alias_codes": ["5C", "E2"],
            "title": "Water Drainage Evacuation Timeout",
            "description": "Water level did not fall below the reset level threshold within 6 minutes of the drain pump being energized.",
            "probable_causes": [
                "Drain filter chamber clogged with lint, coins, hair clips, or debris",
                "Drain pump impeller jammed by foreign object or rotor magnet decoupled",
                "Drain hose elevated above 100 cm or kinked behind machine",
                "Drain pump motor winding burned (nominal 160 to 180 ohms)",
                "Pressure sensor air chamber fouled with detergent sludge"
            ],
            "test_points": [
                {"component": "Drain Pump Coil", "pins": "Pump Terminals", "expected_measurement": "165 Ohm +/- 8%", "mode": "Resistance DMM"},
                {"component": "Drain Pump Supply Voltage", "pins": "PCB CN6 Pin 1-3", "expected_measurement": "230V AC RMS when active", "mode": "AC Voltage"},
                {"component": "Impeller Freedom", "pins": "Pump Faceplate", "expected_measurement": "Smooth magnetic detent rotation", "mode": "Manual tactile"}
            ],
            "severity": "HIGH",
            "estimated_labor_hours": 0.5,
            "recommended_parts": ["PRT-PUMP-DRAIN-30W", "PRT-HOSE-DRAIN-CORRUGATED"]
        },
        "SAMSUNG_WM_3E": {
            "brand": "SAMSUNG",
            "appliance": "WASHING_MACHINE",
            "code": "3E",
            "alias_codes": ["3C", "3E1", "3E2", "3E3", "3E4", "EA", "EB"],
            "title": "Drive Motor Commutation / Tacho Failure",
            "description": "The microcontroller detected inconsistent motor tachometer feedback pulses during motor rotation or motor stalled.",
            "probable_causes": [
                "Motor tachogenerator coil open or magnet ring loose on rotor shaft",
                "Direct Drive Hall sensor PCB latch failure or 5V rail missing",
                "Motor phase winding disconnected or high contact resistance",
                "Inverter PCB IPM IGBT short circuit or gate drive optocoupler failure",
                "Drum heavily overloaded or mechanical bearing locked"
            ],
            "test_points": [
                {"component": "Motor Tacho Coil", "pins": "Tacho Pins 1-2", "expected_measurement": "40 to 50 Ohm (Universal Motor)", "mode": "Resistance"},
                {"component": "Hall Sensor HU/HV/HW", "pins": "Hall 5V / Signal", "expected_measurement": "0V to 5V square wave", "mode": "DC Voltage / Scope"},
                {"component": "Stator Winding Phases", "pins": "U-V, V-W, W-U", "expected_measurement": "8.5 Ohm balanced within 2%", "mode": "Resistance"}
            ],
            "severity": "CRITICAL",
            "estimated_labor_hours": 1.25,
            "recommended_parts": ["PRT-HALL-SENSOR-DD-SNG", "PRT-IPM-INVERTER-SNG", "PRT-MOTOR-STATOR-DD"]
        },
        "SAMSUNG_WM_dE": {
            "brand": "SAMSUNG",
            "appliance": "WASHING_MACHINE",
            "code": "dE",
            "alias_codes": ["dC", "dE1", "dE2", "DOOR"],
            "title": "Door Lock / Latch Open Error",
            "description": "Cycle initiated but door lock switch contact failed to close, or opened during spin.",
            "probable_causes": [
                "Door not firmly pushed shut or striker misaligned",
                "PTC bi-metal door lock solenoid mechanism open or contact points carbonized",
                "Door lock wiring harness pinched or connector oxidized",
                "Main PCB door lock triac drive circuit failure"
            ],
            "test_points": [
                {"component": "Door Lock PTC Solenoid", "pins": "Terminals L-N", "expected_measurement": "800 to 1200 Ohm", "mode": "Resistance"},
                {"component": "Feedback Switch Contact", "pins": "Terminals C-NO", "expected_measurement": "0.0 Ohm when latched", "mode": "Continuity"},
                {"component": "Striker Engagement Depth", "pins": "Door Edge", "expected_measurement": "> 12 mm penetration", "mode": "Caliper"}
            ],
            "severity": "MEDIUM",
            "estimated_labor_hours": 0.5,
            "recommended_parts": ["PRT-DOOR-LOCK-PTC-SNG", "PRT-DOOR-STRIKER-MECH"]
        },
        "SAMSUNG_AC_E101": {
            "brand": "SAMSUNG",
            "appliance": "AIR_CONDITIONER",
            "code": "E101",
            "alias_codes": ["E1-01", "COM_ERR_IN_OUT"],
            "title": "Indoor-Outdoor Unit Communication Error",
            "description": "Indoor PCB lost bidirectional serial data link with the outdoor condenser inverter PCB for over 2 minutes.",
            "probable_causes": [
                "Interconnecting communication wire (F1/F2 or S-Line) severed or loose terminal screw",
                "Severe electrical noise interference from lack of shielded communication cable",
                "Outdoor unit mains power disconnected (tripped breaker or blown outdoor fuse)",
                "Outdoor PCB SMPS secondary +5V or +12V power supply rail dead",
                "Communication interface optocoupler (PC817) on outdoor or indoor board degraded"
            ],
            "test_points": [
                {"component": "Terminal F1-F2 Voltage", "pins": "Comm Terminals", "expected_measurement": "Fluctuating 12V to 24V DC data pulses", "mode": "DC Voltage"},
                {"component": "Outdoor Fuse F101", "pins": "Fuse Leads", "expected_measurement": "< 0.5 Ohm (Continuity)", "mode": "Resistance"},
                {"component": "Outdoor DC Bus", "pins": "Reservoir Caps", "expected_measurement": "310V to 330V DC", "mode": "DC Voltage"}
            ],
            "severity": "HIGH",
            "estimated_labor_hours": 1.0,
            "recommended_parts": ["PRT-PCB-OUTDOOR-INV-SNG", "PRT-OPTOCOUPLER-PC817", "PRT-FUSE-20A-CERAMIC"]
        },

        # =====================================================================
        # LG ELECTRONICS ERROR CODES
        # =====================================================================
        "LG_WM_OE": {
            "brand": "LG",
            "appliance": "WASHING_MACHINE",
            "code": "OE",
            "alias_codes": ["OE_DRAIN", "OE_PUMP"],
            "title": "Drain Pump Failure / Water Not Draining",
            "description": "Water level frequency does not reach empty tub reading (24.8 kHz) after 10 minutes of drain pumping.",
            "probable_causes": [
                "Debris filter at bottom front blocked with coins or threads",
                "Drain pump motor winding burned out or magnetic rotor seized",
                "Drain hose kinked, frozen, or positioned higher than 1 meter",
                "Pressure switch tube clogged with detergent foam or limescale",
                "Main control board drain pump relay contacts welded open"
            ],
            "test_points": [
                {"component": "Drain Pump Motor", "pins": "Pump Plug", "expected_measurement": "160 to 185 Ohm", "mode": "Resistance"},
                {"component": "Pressure Switch (PE)", "pins": "Terminals 1-3", "expected_measurement": "25.0 kHz empty, 21.0 kHz full", "mode": "Frequency"},
                {"component": "PCB Drain Relay Output", "pins": "Connector BL2 Pin 1", "expected_measurement": "230V AC", "mode": "AC Voltage"}
            ],
            "severity": "HIGH",
            "estimated_labor_hours": 0.5,
            "recommended_parts": ["PRT-PUMP-DRAIN-30W", "PRT-FILTER-LINT-LG"]
        },
        "LG_WM_LE": {
            "brand": "LG",
            "appliance": "WASHING_MACHINE",
            "code": "LE",
            "alias_codes": ["LE_MOTOR_LOCK"],
            "title": "Drive Motor Locked / Overload Detected",
            "description": "The Direct Drive motor is restrained from rotating or the Hall sensor feedback failed during torque command.",
            "probable_causes": [
                "Overloaded tub with heavy absorbent rugs or bedspreads",
                "Foreign object (coin, bra wire) trapped between spin tub and outer wash tub",
                "Rotor hub spline teeth stripped on motor spider bracket",
                "Hall sensor assembly (RPS - Rotor Position Sensor) internal chip failure",
                "Stator coil winding phase open or shorted to core ground"
            ],
            "test_points": [
                {"component": "Hall Position Sensor (RPS)", "pins": "Pins 1-4 (Vcc-Gnd)", "expected_measurement": "12V to 15V DC rail", "mode": "DC Voltage"},
                {"component": "Hall Signal Pins", "pins": "Pins 2-4 and 3-4", "expected_measurement": "Toggle 0V to 10V DC when drum turned", "mode": "DC Voltage"},
                {"component": "Stator Winding Resistance", "pins": "Pins 1-2, 2-3, 3-1", "expected_measurement": "5.0 to 15.0 Ohm (identical on all 3)", "mode": "Resistance"}
            ],
            "severity": "CRITICAL",
            "estimated_labor_hours": 1.25,
            "recommended_parts": ["PRT-RPS-HALL-SENSOR-LG", "PRT-ROTOR-BUSHING-LG", "PRT-SPIDER-BRACKET-LG"]
        },
        "LG_WM_CL": {
            "brand": "LG",
            "appliance": "WASHING_MACHINE",
            "code": "CL",
            "alias_codes": ["CHILD_LOCK"],
            "title": "Child Lock Safety Feature Active",
            "description": "Child Lock mode is enabled to prevent children from changing wash settings or opening the door.",
            "probable_causes": [
                "Child Lock activated by customer by holding designated buttons",
                "Not a hardware defect"
            ],
            "test_points": [
                {"component": "Child Lock Override", "pins": "Control Panel", "expected_measurement": "Press and hold [RINSE+SPIN] or [PRE-WASH] for 3 seconds", "mode": "Procedure"}
            ],
            "severity": "LOW",
            "estimated_labor_hours": 0.1,
            "recommended_parts": []
        },
        "LG_AC_CH05": {
            "brand": "LG",
            "appliance": "AIR_CONDITIONER",
            "code": "CH05",
            "alias_codes": ["05", "CH-05"],
            "title": "Indoor-Outdoor Serial Communication Fault",
            "description": "Communication data packet lost between indoor microcomputer and outdoor inverter microprocessor.",
            "probable_causes": [
                "Communication wire (terminal 3 / S) broken, poorly clamped, or transposed with Neutral",
                "Electrical surge damaged outdoor PCB communication transceivers",
                "Outdoor unit power fuse blown (F1A / F2A on PCB)",
                "Active reactor inductor open circuit causing outdoor power outage"
            ],
            "test_points": [
                {"component": "Communication Signal", "pins": "Terminals 1 (N) to 3 (S)", "expected_measurement": "Fluctuating 0V to 75V DC", "mode": "DC Voltage"},
                {"component": "PFC Reactor Inductor", "pins": "Reactor Terminals", "expected_measurement": "< 0.3 Ohm", "mode": "Resistance"},
                {"component": "Outdoor DC Bus Voltage", "pins": "Electrolytic Cap Bank", "expected_measurement": "310V DC steady", "mode": "DC Voltage"}
            ],
            "severity": "HIGH",
            "estimated_labor_hours": 1.0,
            "recommended_parts": ["PRT-PCB-OUTDOOR-INV-LG", "PRT-REACTOR-PFC-LG"]
        },
        "LG_AC_CH21": {
            "brand": "LG",
            "appliance": "AIR_CONDITIONER",
            "code": "CH21",
            "alias_codes": ["21", "IPM_FAULT"],
            "title": "Inverter DC Peak / IPM Hardware Overcurrent",
            "description": "Outdoor Inverter Power Module (IPM) sensed peak current exceeding safe switching limits (>22A peak).",
            "probable_causes": [
                "Compressor mechanical seizure or tight bearings",
                "Compressor winding phase-to-phase short or partial insulation breakdown",
                "IPM internal IGBT punch-through short circuit",
                "Refrigerant overcharged or liquid floodback entering compressor cylinder",
                "Outdoor fan motor failing causing high condensing pressure and compressor overload"
            ],
            "test_points": [
                {"component": "Compressor Winding Resistance", "pins": "Terminals U-V, V-W, W-U", "expected_measurement": "0.6 to 1.8 Ohm balanced within 0.05 Ohm", "mode": "Milliohm Meter"},
                {"component": "Compressor Insulation", "pins": "Each Terminal to Copper Shell", "expected_measurement": "> 50 M-Ohm at 500V DC", "mode": "Megger"},
                {"component": "IPM Diode Check", "pins": "U, V, W to P and N Bus", "expected_measurement": "0.45V to 0.55V forward diode drop", "mode": "Diode DMM"}
            ],
            "severity": "CRITICAL",
            "estimated_labor_hours": 2.0,
            "recommended_parts": ["PRT-COMPRESSOR-DUAL-INV-LG", "PRT-IPM-FSBB30CH60", "PRT-PCB-OUTDOOR-INV-LG"]
        },

        # =====================================================================
        # BOSCH & SIEMENS ERROR CODES
        # =====================================================================
        "BOSCH_WM_E18": {
            "brand": "BOSCH",
            "appliance": "WASHING_MACHINE",
            "code": "E18",
            "alias_codes": ["F18", "E:18"],
            "title": "Drain Pump Filter Blockage / Timeout",
            "description": "Water evacuation time exceeded allowable safety interval.",
            "probable_causes": [
                "Foreign object stuck in coin trap pump impellers",
                "Drain hose siphon trap kinked or blocked",
                "Drain pump motor synchronous winding failure",
                "Pressure switch (Analog sensor) sensing hose blocked with scum"
            ],
            "test_points": [
                {"component": "Pump Motor Resistance", "pins": "Pump Terminals", "expected_measurement": "140 to 170 Ohm", "mode": "Resistance"},
                {"component": "Impeller Magnetism", "pins": "Impeller Blades", "expected_measurement": "Quarter-turn springy magnetic detent", "mode": "Tactile"}
            ],
            "severity": "MEDIUM",
            "estimated_labor_hours": 0.5,
            "recommended_parts": ["PRT-PUMP-DRAIN-30W"]
        },
        "BOSCH_WM_E23": {
            "brand": "BOSCH",
            "appliance": "WASHING_MACHINE",
            "code": "E23",
            "alias_codes": ["F23", "E:23", "AQUASTOP"],
            "title": "AquaStop Safety Anti-Flood System Triggered",
            "description": "Water detected in bottom catch-pan under the machine; float switch activated.",
            "probable_causes": [
                "Internal leak from door boot seal gasket (bellows tear)",
                "Heater element seal or tub seam leak",
                "Drain pump housing cracked or hose clamp loose",
                "AquaStop float switch microswitch stuck closed with debris"
            ],
            "test_points": [
                {"component": "Float Switch", "pins": "Switch Terminals", "expected_measurement": "Open circuit when dry, Closed when floated", "mode": "Continuity"},
                {"component": "Base Pan Inspection", "pins": "Chassis Bottom", "expected_measurement": "Completely dry metal surface", "mode": "Visual"}
            ],
            "severity": "CRITICAL",
            "estimated_labor_hours": 1.5,
            "recommended_parts": ["PRT-DOOR-BELLOWS-BOSCH", "PRT-AQUASTOP-VALVE-ASSY"]
        },
        "BOSCH_WM_E29": {
            "brand": "BOSCH",
            "appliance": "WASHING_MACHINE",
            "code": "E29",
            "alias_codes": ["F29", "E:29"],
            "title": "Water Inlet Flow Rate Too Low",
            "description": "Impeller flow meter detected inadequate water flow volume entering the appliance.",
            "probable_causes": [
                "Low household inlet water pressure",
                "AquaStop hose safety valve inlet screen clogged with sediment",
                "Flow meter reed switch impeller defective",
                "Solenoid valve coil burnt"
            ],
            "test_points": [
                {"component": "Flow Meter Pulses", "pins": "Flow Sensor Pins", "expected_measurement": "Frequency pulses proportional to flow (~200 pulses/liter)", "mode": "Frequency Scope"},
                {"component": "Inlet Valve Coil", "pins": "Valve Terminals", "expected_measurement": "4.0 kOhm +/- 10%", "mode": "Resistance"}
            ],
            "severity": "MEDIUM",
            "estimated_labor_hours": 0.75,
            "recommended_parts": ["PRT-FLOW-METER-BOSCH", "PRT-INLET-VALVE-BOSCH"]
        },

        # =====================================================================
        # DAIKIN INVERTER AC ERROR CODES
        # =====================================================================
        "DAIKIN_AC_U0": {
            "brand": "DAIKIN",
            "appliance": "AIR_CONDITIONER",
            "code": "U0",
            "alias_codes": ["U-00", "LOW_REFRIGERANT"],
            "title": "Refrigerant Shortage / Gas Leakage Detection",
            "description": "Compressor discharge temperature unusually high compared to evaporating pressure and ambient temp.",
            "probable_causes": [
                "Refrigerant leak at indoor or outdoor flare nut connections",
                "Electronic expansion valve (EEV) stepper stuck in closed or restricted position",
                "Liquid pipe thermistor or discharge pipe thermistor reading out of calibration",
                "Compressor operating under extreme undercharge"
            ],
            "test_points": [
                {"component": "Discharge Pipe Thermistor (R3T)", "pins": "Outdoor PCB Plug", "expected_measurement": "20 kOhm at 25C (50k at 0C)", "mode": "Resistance NTC"},
                {"component": "Suction Low-Side Pressure", "pins": "Service Valve Gauge Port", "expected_measurement": "115 to 135 PSIG (R32 cooling mode)", "mode": "Pressure Gauge"},
                {"component": "EEV Stepper Coil", "pins": "Pins 1-5, 2-5, 3-5, 4-5", "expected_measurement": "46 Ohm +/- 3 Ohm each phase", "mode": "Resistance"}
            ],
            "severity": "HIGH",
            "estimated_labor_hours": 2.0,
            "recommended_parts": ["PRT-REF-R32-CYL", "PRT-EEV-STEPPER-DAIKIN", "PRT-NTC-DISCHARGE-DAIKIN"]
        },
        "DAIKIN_AC_U4": {
            "brand": "DAIKIN",
            "appliance": "AIR_CONDITIONER",
            "code": "U4",
            "alias_codes": ["U-04", "COMM_FAIL"],
            "title": "Indoor to Outdoor Transmission System Fault",
            "description": "Microprocessor communication malfunction between indoor unit and outdoor unit.",
            "probable_causes": [
                "Signal wire connection loose, swapped, or interrupted",
                "Outdoor PCB defective or fuse blown",
                "Noise filter board defective",
                "High electromagnetic noise from unshielded power cables"
            ],
            "test_points": [
                {"component": "Terminal 1-2 (Power)", "pins": "Mains Terminals", "expected_measurement": "230V AC +/- 10%", "mode": "AC Voltage"},
                {"component": "Terminal 2-3 (Data Link)", "pins": "Comm Terminals", "expected_measurement": "Varying DC voltage between 10V and 60V DC", "mode": "DC Voltage"},
                {"component": "Outdoor Fuse F1U", "pins": "PCB Fuse Leads", "expected_measurement": "< 0.5 Ohm (Intact)", "mode": "Continuity"}
            ],
            "severity": "HIGH",
            "estimated_labor_hours": 1.0,
            "recommended_parts": ["PRT-PCB-OUTDOOR-DAIKIN", "PRT-FUSE-3.15A"]
        },
        "DAIKIN_AC_E7": {
            "brand": "DAIKIN",
            "appliance": "AIR_CONDITIONER",
            "code": "E7",
            "alias_codes": ["E-07", "DC_FAN_LOCK"],
            "title": "Outdoor DC Fan Motor Malfunction / Lock",
            "description": "Outdoor brushless DC fan motor locked, RPM feedback pulse missing, or motor driver overcurrent.",
            "probable_causes": [
                "Fan motor propeller blocked by tree leaves, twigs, or bent guard",
                "DC fan motor internal IC driver blown by lightning surge",
                "Outdoor PCB fan motor 15V or 310V power rail missing",
                "Motor harness connector pins corroded"
            ],
            "test_points": [
                {"component": "Fan Motor High Voltage DC", "pins": "Pins 1 (Red) to 4 (Blue/GND)", "expected_measurement": "310V DC", "mode": "DC Voltage"},
                {"component": "Fan Motor Vcc Low Voltage", "pins": "Pins 3 (White) to 4 (Blue/GND)", "expected_measurement": "15V DC steady", "mode": "DC Voltage"},
                {"component": "Fan Motor Hall Feedback", "pins": "Pins 5 (Yellow) to 4 (GND)", "expected_measurement": "Pulse train 0V to 5V when spinning", "mode": "DC Voltage"}
            ],
            "severity": "HIGH",
            "estimated_labor_hours": 1.0,
            "recommended_parts": ["PRT-MOTOR-DC-FAN-OUTDOOR-DAIKIN", "PRT-PCB-OUTDOOR-DAIKIN"]
        },

        # =====================================================================
        # WHIRLPOOL ERROR CODES
        # =====================================================================
        "WHIRLPOOL_WM_F21": {
            "brand": "WHIRLPOOL",
            "appliance": "WASHING_MACHINE",
            "code": "F21",
            "alias_codes": ["F-21", "DRAIN_LONG"],
            "title": "Long Drain Problem",
            "description": "Drain routine exceeded 8 minutes without drum emptying below reset point.",
            "probable_causes": [
                "Drain filter chamber clogged with debris",
                "Drain pump motor damaged or disconnected",
                "Drain hose siphon break clogged",
                "Pressure switch tube pinched or blocked"
            ],
            "test_points": [
                {"component": "Drain Pump Coil", "pins": "Terminals", "expected_measurement": "165 Ohm +/- 10%", "mode": "Resistance"},
                {"component": "Analog Pressure Sensor", "pins": "Pins 1-3", "expected_measurement": "2.5V DC at atmospheric empty tub", "mode": "DC Voltage"}
            ],
            "severity": "HIGH",
            "estimated_labor_hours": 0.5,
            "recommended_parts": ["PRT-PUMP-DRAIN-30W"]
        },
        "WHIRLPOOL_WM_F06": {
            "brand": "WHIRLPOOL",
            "appliance": "WASHING_MACHINE",
            "code": "F06",
            "alias_codes": ["F-06", "DRIVE_MOTOR_TACHO"],
            "title": "Drive Motor Tachometer Error",
            "description": "Control unit cannot detect motor speed feedback pulses.",
            "probable_causes": [
                "Motor tacho coil open circuit",
                "Motor carbon brushes worn below 1 cm length (universal motors)",
                "Wiring harness connector on motor terminal block disconnected",
                "Main PCB motor triac failure"
            ],
            "test_points": [
                {"component": "Tacho Generator Coil", "pins": "Motor Terminals 1-2", "expected_measurement": "65 to 70 Ohm", "mode": "Resistance"},
                {"component": "Motor Carbon Brushes", "pins": "Brush Holders", "expected_measurement": "> 15 mm remaining brush length", "mode": "Visual Caliper"}
            ],
            "severity": "HIGH",
            "estimated_labor_hours": 1.0,
            "recommended_parts": ["PRT-CARBON-BRUSHES-SET", "PRT-MOTOR-TACHO-COIL"]
        },

        # =====================================================================
        # IFB WASHING MACHINE ERROR CODES
        # =====================================================================
        "IFB_WM_ERR01": {
            "brand": "IFB",
            "appliance": "WASHING_MACHINE",
            "code": "Err01",
            "alias_codes": ["E01", "DOOR_OPEN"],
            "title": "Door Interlock Open / Not Locked",
            "description": "Door lock PTC contact failed to engage after program start button was pressed.",
            "probable_causes": [
                "Door not shut firmly against gasket",
                "PTC door safety switch mechanism contacts damaged",
                "Wiring harness terminal on lock module burnt",
                "Microcontroller triac driver fault"
            ],
            "test_points": [
                {"component": "Door Lock Solenoid", "pins": "Pin 1-3", "expected_measurement": "750 to 1100 Ohm", "mode": "Resistance"},
                {"component": "Feedback Switch", "pins": "Pin 2-3", "expected_measurement": "0 Ohm when latched", "mode": "Continuity"}
            ],
            "severity": "MEDIUM",
            "estimated_labor_hours": 0.5,
            "recommended_parts": ["PRT-DOOR-LOCK-IFB"]
        },
        "IFB_WM_ERR02": {
            "brand": "IFB",
            "appliance": "WASHING_MACHINE",
            "code": "Err02",
            "alias_codes": ["E02", "WATER_TAP"],
            "title": "Water Fill Time Exceeded (No Water Inflow)",
            "description": "Pressure switch does not detect water level rising to minimum threshold within 8 minutes.",
            "probable_causes": [
                "External tap closed or municipal water pressure too low",
                "Inlet hose mesh filter clogged with sand and mud",
                "Dual water solenoid valve coil open circuit",
                "Pressure switch air bell tube blocked with detergent scum"
            ],
            "test_points": [
                {"component": "Inlet Solenoid Coil", "pins": "Terminals", "expected_measurement": "3.8 kOhm to 4.2 kOhm", "mode": "Resistance"},
                {"component": "Inflow Pressure", "pins": "Inlet Hose", "expected_measurement": "> 0.3 Bar", "mode": "Pressure Gauge"}
            ],
            "severity": "MEDIUM",
            "estimated_labor_hours": 0.5,
            "recommended_parts": ["PRT-VALVE-COLD-2WAY"]
        },
        "IFB_WM_ERR03": {
            "brand": "IFB",
            "appliance": "WASHING_MACHINE",
            "code": "Err03",
            "alias_codes": ["E03", "DRAIN_FAIL"],
            "title": "Water Drainage Failure",
            "description": "Tub failed to empty water within 6 minutes of drain pump activation.",
            "probable_causes": [
                "Foreign object obstructing front coin trap pump filter",
                "Drain pump motor synchronous winding open",
                "Siphon drain pipe kinked or blocked"
            ],
            "test_points": [
                {"component": "Drain Pump Coil", "pins": "Motor Terminals", "expected_measurement": "165 Ohm +/- 8%", "mode": "Resistance"},
                {"component": "Supply Voltage", "pins": "Pump Plug", "expected_measurement": "230V AC", "mode": "AC Voltage"}
            ],
            "severity": "HIGH",
            "estimated_labor_hours": 0.5,
            "recommended_parts": ["PRT-PUMP-DRAIN-30W"]
        },
        "IFB_WM_ERR06": {
            "brand": "IFB",
            "appliance": "WASHING_MACHINE",
            "code": "Err06",
            "alias_codes": ["E06", "MOTOR_TACHO"],
            "title": "Motor Rotation / Tachometer Error",
            "description": "Motor speed feedback missing or motor stalled during wash cycle.",
            "probable_causes": [
                "Tachogenerator coil open circuit",
                "Carbon brushes worn below minimum limit",
                "Motor thermal protector switch (Klixon) tripped due to overload",
                "Motor triac BTB16 on PCB shorted"
            ],
            "test_points": [
                {"component": "Tacho Generator", "pins": "Pins 1-2 on Motor Connector", "expected_measurement": "65 Ohm +/- 5 Ohm", "mode": "Resistance"},
                {"component": "Carbon Brushes", "pins": "Brush Holders", "expected_measurement": "> 15 mm length", "mode": "Visual"}
            ],
            "severity": "HIGH",
            "estimated_labor_hours": 1.0,
            "recommended_parts": ["PRT-CARBON-BRUSHES-SET", "PRT-MOTOR-TACHO-COIL"]
        },

        # =====================================================================
        # VOLTAS AIR CONDITIONER ERROR CODES
        # =====================================================================
        "VOLTAS_AC_E1": {
            "brand": "VOLTAS",
            "appliance": "AIR_CONDITIONER",
            "code": "E1",
            "alias_codes": ["E-01", "ROOM_SENSOR"],
            "title": "Indoor Room Ambient Temperature Sensor Fault",
            "description": "Indoor suction room temperature thermistor circuit is open or shorted.",
            "probable_causes": [
                "10k NTC room sensor disconnected from indoor PCB CN1 connector",
                "Sensor probe damaged by rat chew or corrosion",
                "Microcontroller ADC analog input channel pulled to ground"
            ],
            "test_points": [
                {"component": "Room NTC Sensor", "pins": "CN1 Pins 1-2", "expected_measurement": "10 kOhm at 25C (12.5k at 20C)", "mode": "Resistance NTC"},
                {"component": "ADC Bias Voltage", "pins": "PCB CN1 Header", "expected_measurement": "5.0V DC with sensor unplugged", "mode": "DC Voltage"}
            ],
            "severity": "MEDIUM",
            "estimated_labor_hours": 0.5,
            "recommended_parts": ["PRT-NTC-10K"]
        },
        "VOLTAS_AC_E2": {
            "brand": "VOLTAS",
            "appliance": "AIR_CONDITIONER",
            "code": "E2",
            "alias_codes": ["E-02", "COIL_SENSOR"],
            "title": "Indoor Evaporator Coil Pipe Sensor Fault",
            "description": "Evaporator copper pipe thermistor reading out of acceptable -30C to 80C range.",
            "probable_causes": [
                "Copper pipe pocket thermistor dislodged or corroded",
                "Sensor shorted to copper tube surface",
                "PCB pull-up resistor drifted"
            ],
            "test_points": [
                {"component": "Evaporator Pipe NTC", "pins": "CN2 Pins 1-2", "expected_measurement": "10 kOhm at 25C", "mode": "Resistance NTC"},
                {"component": "Pocket Clip", "pins": "Copper Pocket", "expected_measurement": "Firm spring clip contact with thermal paste", "mode": "Visual"}
            ],
            "severity": "MEDIUM",
            "estimated_labor_hours": 0.5,
            "recommended_parts": ["PRT-NTC-10K"]
        },
        "VOLTAS_AC_F1": {
            "brand": "VOLTAS",
            "appliance": "AIR_CONDITIONER",
            "code": "F1",
            "alias_codes": ["F-01", "OUTDOOR_MODULE_IPM"],
            "title": "Outdoor IPM Inverter Module Protection Trip",
            "description": "Hardware overcurrent or thermal shutdown triggered by outdoor Inverter Power Module.",
            "probable_causes": [
                "Compressor locked rotor or tight bearing friction",
                "Condenser fan motor seized causing severe head pressure surge",
                "IPM internal IGBT punch-through short",
                "DC link capacitor bank dried up (high ESR)"
            ],
            "test_points": [
                {"component": "Compressor Windings", "pins": "U-V, V-W, W-U", "expected_measurement": "1.2 Ohm balanced", "mode": "Resistance"},
                {"component": "Outdoor DC Bus", "pins": "Main Electrolytic Caps", "expected_measurement": "310V to 325V DC", "mode": "DC Voltage"}
            ],
            "severity": "CRITICAL",
            "estimated_labor_hours": 1.5,
            "recommended_parts": ["PRT-IPM-FSBB30CH60", "PRT-PCB-OUTDOOR-INV-SNG"]
        },

        # =====================================================================
        # BLUE STAR AIR CONDITIONER ERROR CODES
        # =====================================================================
        "BLUESTAR_AC_EC": {
            "brand": "BLUE STAR",
            "appliance": "AIR_CONDITIONER",
            "code": "EC",
            "alias_codes": ["E-C", "GAS_LEAK"],
            "title": "Refrigerant Gas Leakage / Undercharge Protection",
            "description": "Indoor coil temperature does not drop within 15 minutes of compressor engagement.",
            "probable_causes": [
                "Refrigerant leak at indoor/outdoor brass flare connections",
                "Compressor running without gas, high risk of winding overheat",
                "Indoor pipe thermistor detached from copper suction tube"
            ],
            "test_points": [
                {"component": "Suction Pressure", "pins": "Low Side Valve Port", "expected_measurement": "115 to 135 PSIG (R32) / 60 to 75 PSIG (R22)", "mode": "Pressure Gauge"},
                {"component": "Flare Joints", "pins": "Liquid & Suction Lines", "expected_measurement": "Zero bubble formation with soap solution", "mode": "Leak Test"}
            ],
            "severity": "HIGH",
            "estimated_labor_hours": 2.0,
            "recommended_parts": ["PRT-REF-R32-CYL"]
        },
        "BLUESTAR_AC_E4": {
            "brand": "BLUE STAR",
            "appliance": "AIR_CONDITIONER",
            "code": "E4",
            "alias_codes": ["E-04", "INDOOR_FAN"],
            "title": "Indoor Blower Fan Motor RPM Feedback Missing",
            "description": "Indoor fan hall sensor pulse train not detected for over 30 seconds while fan command active.",
            "probable_causes": [
                "Indoor blower motor fan capacitor (1.5uF) open or dried up",
                "Blower wheel cross-flow squirrel cage stuck with dirt or geckos",
                "Internal Hall IC sensor inside blower motor burned"
            ],
            "test_points": [
                {"component": "Blower Capacitor", "pins": "Capacitor Leads", "expected_measurement": "1.5 uF +/- 5%", "mode": "Capacitance DMM"},
                {"component": "Hall Feedback", "pins": "CN3 Pin 2-3", "expected_measurement": "0V to 5V pulse train", "mode": "DC Voltage / Scope"}
            ],
            "severity": "MEDIUM",
            "estimated_labor_hours": 0.75,
            "recommended_parts": ["PRT-CAP-1.5UF-FAN", "PRT-MOTOR-BLOWER-INDOOR"]
        },

        # =====================================================================
        # GODREJ REFRIGERATOR ERROR CODES
        # =====================================================================
        "GODREJ_REF_E0": {
            "brand": "GODREJ",
            "appliance": "REFRIGERATOR",
            "code": "E0",
            "alias_codes": ["E-00", "COMM_FAIL"],
            "title": "Main PCB to Inverter Drive PCB Communication Fault",
            "description": "Display/Main control board lost serial synchronization with the inverter compressor driver.",
            "probable_causes": [
                "Wiring harness connector near compressor compartment loose",
                "Inverter drive board power rail missing (blown fuse F1)",
                "Main board communication optocoupler defective"
            ],
            "test_points": [
                {"component": "Serial Data Link", "pins": "Pin 1-2 (Rx/Tx)", "expected_measurement": "Fluctuating 0V to 5V DC", "mode": "DC Voltage"},
                {"component": "Inverter Board Fuse", "pins": "Fuse Leads", "expected_measurement": "< 0.5 Ohm", "mode": "Continuity"}
            ],
            "severity": "HIGH",
            "estimated_labor_hours": 1.0,
            "recommended_parts": ["PRT-PCB-INVERTER-GODREJ", "PRT-FUSE-3.15A"]
        },
        "GODREJ_REF_F1": {
            "brand": "GODREJ",
            "appliance": "REFRIGERATOR",
            "code": "F1",
            "alias_codes": ["F-01", "FREEZER_SENSOR"],
            "title": "Freezer Compartment Temperature Sensor Error",
            "description": "Freezer NTC thermistor reading open circuit (>100k) or short circuit (<100 ohms).",
            "probable_causes": [
                "NTC sensor failed due to internal moisture penetration",
                "Harness wire severed behind back evaporator cover",
                "PCB sensing resistor drift"
            ],
            "test_points": [
                {"component": "Freezer NTC Probe", "pins": "Sensor Connector", "expected_measurement": "10 kOhm at 25C (32k at 0C, 75k at -18C)", "mode": "Resistance NTC"}
            ],
            "severity": "MEDIUM",
            "estimated_labor_hours": 0.5,
            "recommended_parts": ["PRT-NTC-10K"]
        },

        # =====================================================================
        # HAIER APPLIANCE ERROR CODES
        # =====================================================================
        "HAIER_WM_E4": {
            "brand": "HAIER",
            "appliance": "WASHING_MACHINE",
            "code": "E4",
            "alias_codes": ["E-04", "DRAIN_SLOW"],
            "title": "Water Drainage Timeout",
            "description": "Water level does not decrease below empty tub level within 4 minutes.",
            "probable_causes": [
                "Drain filter coin trap blocked with coins and threads",
                "Drain hose exit nozzle immersed in standing water (siphoning)",
                "Drain pump motor synchronous impeller jammed"
            ],
            "test_points": [
                {"component": "Drain Pump Coil", "pins": "Pump Terminals", "expected_measurement": "165 Ohm +/- 10%", "mode": "Resistance"},
                {"component": "Voltage at Drain Phase", "pins": "Pump Connector", "expected_measurement": "230V AC", "mode": "AC Voltage"}
            ],
            "severity": "HIGH",
            "estimated_labor_hours": 0.5,
            "recommended_parts": ["PRT-PUMP-DRAIN-30W"]
        },
        "HAIER_AC_F3": {
            "brand": "HAIER",
            "appliance": "AIR_CONDITIONER",
            "code": "F3",
            "alias_codes": ["F-03", "IPM_MODULE"],
            "title": "Outdoor Inverter Power Module Hardware Trip",
            "description": "Compressor peak drive current exceeded safety limit (>20A) or thermal shutdown active.",
            "probable_causes": [
                "Compressor mechanical seizure or high friction",
                "Outdoor condenser coil heavily blocked with dust and mud",
                "IPM module IGBT punch-through short circuit"
            ],
            "test_points": [
                {"component": "Compressor Stator", "pins": "U-V, V-W, W-U", "expected_measurement": "0.9 to 1.5 Ohm balanced", "mode": "Resistance"},
                {"component": "IPM Diodes", "pins": "Phase Pins to DC Bus", "expected_measurement": "0.45V to 0.55V forward drop", "mode": "Diode DMM"}
            ],
            "severity": "CRITICAL",
            "estimated_labor_hours": 1.5,
            "recommended_parts": ["PRT-IPM-FSBB30CH60", "PRT-PCB-OUTDOOR-INV-SNG"]
        },

        # =====================================================================
        # CARRIER AIR CONDITIONER ERROR CODES
        # =====================================================================
        "CARRIER_AC_E1": {
            "brand": "CARRIER",
            "appliance": "AIR_CONDITIONER",
            "code": "E1",
            "alias_codes": ["E-01", "HIGH_PRESSURE"],
            "title": "High Pressure Switch / Outdoor Overheat Protection",
            "description": "High pressure switch (HPS) opened due to condensing pressure exceeding 42 bar (600 PSIG).",
            "probable_causes": [
                "Outdoor condenser fan motor failed or capacitor blown",
                "Condenser coil completely blocked with dirt, fluff, or leaf matter",
                "Non-condensable air in refrigeration circuit from improper evacuation",
                "Refrigerant overcharged"
            ],
            "test_points": [
                {"component": "High Pressure Switch", "pins": "HPS Switch Terminals", "expected_measurement": "0.0 Ohm (Closed normally)", "mode": "Continuity"},
                {"component": "Head Pressure", "pins": "Discharge Valve Port", "expected_measurement": "< 380 PSIG (R32 / R410A cooling)", "mode": "Pressure Gauge"}
            ],
            "severity": "HIGH",
            "estimated_labor_hours": 1.0,
            "recommended_parts": ["PRT-CAP-45UF", "PRT-MOTOR-DC-FAN-OUTDOOR-DAIKIN"]
        }
    }

    def __init__(self):
        self._lookup_count = 0

    def query_error(self, code: str, brand: Optional[str] = None, appliance: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Multi-brand query matcher for error codes.
        Supports fuzzy matching across aliases and specific brand/appliance filters.
        """
        self._lookup_count += 1
        clean_code = code.strip().upper().replace(" ", "").replace("-", "").replace(":", "")
        brand_clean = brand.strip().upper() if brand else None
        appliance_clean = appliance.strip().upper() if appliance else None

        results = []

        for key, entry in self.ERROR_CATALOG.items():
            # Check brand filter
            if brand_clean and entry["brand"] != brand_clean:
                continue

            # Check appliance filter
            if appliance_clean and entry["appliance"] != appliance_clean:
                continue

            # Check direct code match
            entry_code_clean = entry["code"].replace(" ", "").replace("-", "").replace(":", "").upper()
            code_matched = (clean_code == entry_code_clean) or (clean_code in entry_code_clean)

            # Check alias codes
            if not code_matched:
                for alias in entry.get("alias_codes", []):
                    alias_clean = alias.replace(" ", "").replace("-", "").replace(":", "").upper()
                    if clean_code == alias_clean or clean_code in alias_clean:
                        code_matched = True
                        break

            if code_matched:
                results.append(entry)

        return results

    def get_supported_brands(self) -> List[str]:
        """Return list of distinct OEM brands covered in knowledge base."""
        brands = set(entry["brand"] for entry in self.ERROR_CATALOG.values())
        return sorted(list(brands))

    def get_statistics(self) -> Dict[str, Any]:
        """Return inventory statistics of knowledge base."""
        return {
            "total_documented_error_codes": len(self.ERROR_CATALOG),
            "total_brands": len(self.get_supported_brands()),
            "brands": self.get_supported_brands(),
            "query_operations_served": self._lookup_count
        }


# Global singleton instance
oem_error_knowledgebase = OEMErrorKnowledgeBase()
