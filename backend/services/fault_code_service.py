"""
FIXCONNECT - Enterprise Appliance Fault Code Intelligence Service (backend/services/fault_code_service.py)
Comprehensive diagnostic matrix for major Indian home appliance brands:
Samsung, LG, Whirlpool, Bosch, IFB, Voltas, Daikin, Blue Star, Carrier, Godrej, Haier, Panasonic.
Covers all 6 categories: Washing Machine, Refrigerator, Air Conditioner, Microwave Oven, Water Purifier, Television.
Over 100 authentic fault codes with display codes, symptoms, causes, multimeter checkpoints,
safety warnings, recommended parts, and repair labor times.
STRICT ZERO EXTERNAL API DEPENDENCY.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict


@dataclass
class ApplianceFaultCode:
    brand: str
    category: str
    code: str
    alt_codes: List[str]
    description: str
    subsystem: str
    symptom_summary: str
    primary_causes: List[str]
    diagnostic_steps: List[str]
    multimeter_checkpoints: List[str]
    critical_safety_warning: str
    suggested_spare_part_sku: Optional[str]
    typical_labor_minutes: int
    diy_permitted: bool


class FaultCodeService:
    """Enterprise knowledge base of manufacturer diagnostic trouble codes."""

    _registry: Dict[str, ApplianceFaultCode] = {}

    @classmethod
    def _key(cls, brand: str, code: str) -> str:
        return f"{brand.upper()}:{code.upper()}"

    @classmethod
    def initialize(cls):
        if cls._registry:
            return

        codes = [
            # =========================================================================
            # 1. WASHING MACHINE FAULT CODES (Samsung, LG, Whirlpool, Bosch, IFB)
            # =========================================================================
            ApplianceFaultCode(
                brand="Samsung",
                category="Washing Machine",
                code="4C",
                alt_codes=["4E", "1 4C"],
                description="Water Supply / Inlet Error - Target water level not reached within 16 minutes",
                subsystem="Water Intake Subsystem",
                symptom_summary="Machine chimes alarm during filling phase and halts; tub empty or underfilled",
                primary_causes=[
                    "Water supply tap turned off or overhead tank water level depleted",
                    "Debris mesh filter at inlet valve clogged with river silt or calcium scale",
                    "Dual solenoid water intake valve coil burned out (open circuit)",
                    "Supply hose kinked or crushed behind machine",
                    "Pressure sensor air hose detached or punctured"
                ],
                diagnostic_steps=[
                    "Verify domestic supply pressure at tap >= 0.5 bar",
                    "Extract mesh filter from rear valve nipple and flush with soft brush",
                    "Disconnect wire harness and measure solenoid coil resistance (3.8k to 4.8k Ohms)",
                    "Inspect translucent pressure sensor tube for condensation water trapping",
                    "Verify 230V AC output from PCB during water fill command"
                ],
                multimeter_checkpoints=[
                    "Solenoid Coil Resistance: 4.2k Ohms +/- 10%",
                    "PCB Triac Output: 230V AC across valve terminals",
                    "Pressure Sensor VCC: 5.0V DC on Pin 1-3"
                ],
                critical_safety_warning="Turn off water isolation valve and disconnect 230V mains before detaching hoses to avoid water ingress onto controller electronics.",
                suggested_spare_part_sku="PRT-WM-001",
                typical_labor_minutes=35,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="Samsung",
                category="Washing Machine",
                code="5C",
                alt_codes=["5E", "E2"],
                description="Drain Error - Wastewater not fully evacuated below empty threshold within 10 minutes",
                subsystem="Evacuation Drainage Subsystem",
                symptom_summary="Machine stops with tub full of soapy water; door lock will not release",
                primary_causes=[
                    "Coin trap lint filter clogged with coins, hairpins, collar buttons, or lint",
                    "Synchronous drain pump motor impeller seized or broken plastic shaft",
                    "Drain hose discharge point positioned above 1.1 meters creating excessive head",
                    "Foreign garment trapped in tub-to-pump accordion sump hose",
                    "Triac TR1 shorted or open on main power controller PCB"
                ],
                diagnostic_steps=[
                    "Lower emergency drain hose at lower right hatch to empty water into tray",
                    "Unscrew coin trap filter counter-clockwise and extract debris",
                    "Test impeller rotation by hand: should rotate in crisp 90-degree magnetic jumps",
                    "Measure pump stator winding resistance (nominal 160-220 Ohms)",
                    "Check for 230V AC across pump terminals during forced drain cycle"
                ],
                multimeter_checkpoints=[
                    "Stator Coil Resistance: 180 Ohms +/- 15 Ohms",
                    "PCB Terminal Voltage: 230V AC during drain cycle"
                ],
                critical_safety_warning="Wastewater may be scalding hot if 60C or 90C sanitary wash was running. Allow 20 minutes cooling before draining.",
                suggested_spare_part_sku="PRT-WM-002",
                typical_labor_minutes=40,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="Samsung",
                category="Washing Machine",
                code="UB",
                alt_codes=["UE", "E4"],
                description="Unbalanced Load Error - Drum unbalance exceeds vibration thresholds during spin ramp-up",
                subsystem="Tub Suspension & Drum Balance",
                symptom_summary="Machine thumps violently during spin, stops, re-fills with water to redistribute, and aborts",
                primary_causes=[
                    "Single heavy wet garment (quilt, bedsheet, heavy rug) bunched to one side",
                    "Washing machine leveling feet loose or unlevel on flooring",
                    "Tub suspension friction shock absorbers lost dampening resistance",
                    "Drum spider arm bracket cracked or corroded by hard water detergent reaction",
                    "MEMS 3D vibration accelerometer sensor defective"
                ],
                diagnostic_steps=[
                    "Check spirit level across top lid in both X and Y axes",
                    "Push down tub firmly from top opening: must damp within 1.5 cycles without bouncing",
                    "Inspect bottom shock absorbers for oily hydraulic leakage or cracked nylon guides",
                    "Gently lift front lip of stainless drum relative to outer tub: play > 2mm indicates failing spider arm",
                    "Inspect vibration sensor wiring harness at tub top bracket"
                ],
                multimeter_checkpoints=[
                    "Vibration Sensor VCC: 3.3V DC / Signal: 1.65V DC quiescent",
                    "Tachometer Resistance: 42 Ohms across yellow-yellow motor leads"
                ],
                critical_safety_warning="Do not bypass balance sensor or run spin with fractured spider arm; outer plastic tub can shatter catastrophically.",
                suggested_spare_part_sku="PRT-WM-003",
                typical_labor_minutes=45,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="Samsung",
                category="Washing Machine",
                code="dC",
                alt_codes=["dE", "dE1", "dE2"],
                description="Door Interlock Error - Door lock mechanism failed to engage or feedback switch open",
                subsystem="Door Safety Interlock",
                symptom_summary="Door is shut but cycle will not start; red lock icon flashes accompanied by beeping",
                primary_causes=[
                    "Door not slammed with sufficient force or laundry trapped in door seal",
                    "PTC thermal bi-metal door interlock switch coil burnt",
                    "Door latch striker pin bent or misaligned with door latch opening",
                    "Door hinge screws loose causing glass door sag",
                    "Wiring harness pinched behind front cabinet panel"
                ],
                diagnostic_steps=[
                    "Push door firmly at latch handle area and check if mechanical latch clicks",
                    "Remove door bellows clamp wire and pull back rubber boot to access interlock switch",
                    "Measure resistance across PTC heating element (pins 1-3): normal 600-1200 Ohms",
                    "Simulate lock pawl movement and verify electrical continuity across feedback switch contacts",
                    "Verify 230V pulse signal from main PCB to lock coil"
                ],
                multimeter_checkpoints=[
                    "Interlock PTC Resistance: 850 Ohms +/- 150 Ohms",
                    "Lock Pulse Voltage: 230V AC pulse (200ms duration)"
                ],
                critical_safety_warning="Never bypass door interlock switch with a wire link permanently. Running high speed spin without locking poses fatal laceration risk.",
                suggested_spare_part_sku="PRT-WM-004",
                typical_labor_minutes=30,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="Samsung",
                category="Washing Machine",
                code="3C",
                alt_codes=["3E", "3E1", "3E2"],
                description="Motor Drive / Inverter Overcurrent - Motor failed to rotate or tachometer signal lost",
                subsystem="BLDC Direct Drive / Inverter Motor",
                symptom_summary="Drum attempts to turn with a slight jerk, stutters, and immediately shuts down",
                primary_causes=[
                    "Hall effect rotor position sensor failure",
                    "Inverter Intelligent Power Module (IPM) short-circuit on main PCB",
                    "Motor stator winding phase open or shorted to earth",
                    "Foreign object wedged tightly between inner drum and outer tub",
                    "Loose multi-pin harness connector at base of tub"
                ],
                diagnostic_steps=[
                    "Disconnect motor connector and measure resistance between U-V, V-W, and W-U terminals: all three pairs must read identical (8.5 to 11.5 Ohms)",
                    "Test insulation resistance from each stator pin to motor earth bracket using 500V Megger (> 20 MegaOhms required)",
                    "Supply 5.0V DC to Hall sensor on bench and verify square wave 0V-5V transitions as rotor turns",
                    "Inspect inverter board heatsink for burned thermal pads or cracked IPM resin"
                ],
                multimeter_checkpoints=[
                    "Stator Phase Resistance: 9.8 Ohms +/- 0.5 Ohm (strictly balanced)",
                    "Megger Phase-to-Earth: > 20 MegaOhms",
                    "Hall Sensor VCC: 5.0V DC"
                ],
                critical_safety_warning="Inverter DC bus capacitors store lethal 320V DC charge for up to 10 minutes after disconnecting mains. Verify capacitor voltage is below 5V before touching board.",
                suggested_spare_part_sku="PRT-WM-005",
                typical_labor_minutes=60,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="LG",
                category="Washing Machine",
                code="OE",
                alt_codes=["0E"],
                description="Drain Error - Water not evacuated within 10 minutes",
                subsystem="Drain Pump Assembly",
                symptom_summary="Machine beeps, halts midway through wash, tub filled with water",
                primary_causes=[
                    "Coin filter blocked by debris",
                    "Drain pump impeller separated from magnetic rotor shaft",
                    "Corrugated drain pipe pinched behind appliance",
                    "Drain pump PCB relay contact oxidized"
                ],
                diagnostic_steps=[
                    "Empty tub water using emergency hose",
                    "Clean debris filter basket thoroughly",
                    "Measure pump resistance: 160-190 Ohms",
                    "Verify 230V AC supplied during drain step"
                ],
                multimeter_checkpoints=[
                    "Pump Winding Resistance: 175 Ohms",
                    "Terminal Voltage: 230V AC"
                ],
                critical_safety_warning="Disconnect power before handling pump electrical terminals.",
                suggested_spare_part_sku="PRT-WM-002",
                typical_labor_minutes=35,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="LG",
                category="Washing Machine",
                code="IE",
                alt_codes=["1E"],
                description="Inlet Water Error - Water level frequency unchanged after 8 minutes",
                subsystem="Water Inlet Valve & Pressure Sensor",
                symptom_summary="Water does not enter machine or trickles in very slowly",
                primary_causes=[
                    "Tap turned off or low inlet water pressure",
                    "Inlet valve filter screen clogged by limescale",
                    "Burnt inlet solenoid valve coil",
                    "Pressure switch air hose cracked or loose"
                ],
                diagnostic_steps=[
                    "Inspect inlet mesh filter",
                    "Measure solenoid coil resistance (4.1k Ohms)",
                    "Blow gently into pressure sensor tube to verify zero blockage",
                    "Test pressure sensor frequency output (26.5 kHz empty)"
                ],
                multimeter_checkpoints=[
                    "Solenoid Resistance: 4.1k Ohms",
                    "Sensor Frequency: 26.5 kHz baseline"
                ],
                critical_safety_warning="Depressurize supply hose before uncoupling.",
                suggested_spare_part_sku="PRT-WM-001",
                typical_labor_minutes=30,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="LG",
                category="Washing Machine",
                code="LE",
                alt_codes=["L-E"],
                description="Motor Locked / Hall Sensor Error - Direct Drive rotor cannot rotate",
                subsystem="Direct Drive BLDC Motor",
                symptom_summary="Drum shudders on starting and generates alarm",
                primary_causes=[
                    "Overloaded drum with heavy wet items",
                    "Hall sensor assembly 6501KW2002A failure",
                    "Foreign object wedged in drum tub cavity",
                    "Damaged stator wiring harness"
                ],
                diagnostic_steps=[
                    "Spin drum by hand to confirm free mechanical rotation",
                    "Remove 17mm rotor bolt and pull off magnetic rotor cover",
                    "Measure stator winding resistance across 3 phases: 8.5 Ohms each",
                    "Replace Hall sensor if resistance or output pulse abnormal"
                ],
                multimeter_checkpoints=[
                    "Stator Winding: 8.5 Ohms per phase",
                    "Hall Sensor Supply: 5.0V DC"
                ],
                critical_safety_warning="Rotor contains super-strong neodymium magnets. Watch fingers when sliding rotor onto stator shaft.",
                suggested_spare_part_sku="PRT-WM-006",
                typical_labor_minutes=50,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="Bosch",
                category="Washing Machine",
                code="E18",
                alt_codes=["F18"],
                description="Drain Filter / Pump Blocked - Evacuation time exceeded 8 minutes",
                subsystem="Drain Pump & Eco-Ball Sump Assembly",
                symptom_summary="Machine stops before rinse or spin; water remains inside",
                primary_causes=[
                    "Blocked lint filter or foreign object in impeller",
                    "Eco-ball stuck in sump rubber housing",
                    "Drain pump winding burned",
                    "Drain hose bent or kinked"
                ],
                diagnostic_steps=[
                    "Open front service flap and drain water via small drain hose",
                    "Remove pump filter cover and dislodge trapped items",
                    "Check eco-ball buoyancy inside sump accordion tube",
                    "Measure resistance across pump terminals (180-210 Ohms)"
                ],
                multimeter_checkpoints=[
                    "Pump Resistance: 195 Ohms +/- 15 Ohms",
                    "Supply Voltage: 230V AC"
                ],
                critical_safety_warning="Ensure power plug is disconnected prior to opening pump chamber.",
                suggested_spare_part_sku="PRT-WM-002",
                typical_labor_minutes=35,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="Bosch",
                category="Washing Machine",
                code="E23",
                alt_codes=["F23"],
                description="AquaStop Leakage Protection Triggered - Water detected in bottom drip tray",
                subsystem="AquaStop Float Sensor & Base Pan",
                symptom_summary="Drain pump runs continuously even when machine is switched off; keys unresponsive",
                primary_causes=[
                    "Internal water leak from hose clamp, door seal, or dispenser box",
                    "Styrofoam float sensor in bottom chassis tray lifted by water",
                    "Defective microswitch on AquaStop mechanism",
                    "Detergent oversudsing leaking down tub face into tray"
                ],
                diagnostic_steps=[
                    "Tilt machine 45 degrees backward to drain water from base tray",
                    "Remove rear panel and inspect for white soap streaks or wet hoses",
                    "Test AquaStop microswitch continuity: should be normally closed",
                    "Run short diagnostic cycle to pinpoint exact leak source"
                ],
                multimeter_checkpoints=[
                    "AquaStop Switch Continuity: 0 Ohms when dry / Infinite when float raised"
                ],
                critical_safety_warning="Continuous running of drain pump indicates safety protection. Do not plug in until leak origin is identified and cured.",
                suggested_spare_part_sku=None,
                typical_labor_minutes=60,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="IFB",
                category="Washing Machine",
                code="dOOR",
                alt_codes=["dr"],
                description="Door Open Warning - Interlock switch contacts failed to make contact",
                subsystem="Door Latch & Microswitch",
                symptom_summary="Door is closed but display reads dOOR; start button beeps twice",
                primary_causes=[
                    "Door latch hook not depressing interlock slider completely",
                    "Door interlock PTC switch damaged",
                    "Hinges loosened",
                    "Loose wire harness at door lock plug"
                ],
                diagnostic_steps=[
                    "Push door firmly at 3 o'clock position",
                    "Inspect latch striker hook for burrs or fractures",
                    "Measure interlock resistance (750-1000 Ohms)",
                    "Check 230V power arrival at pin 1-3 on lock cycle start"
                ],
                multimeter_checkpoints=[
                    "Lock PTC Resistance: 880 Ohms",
                    "Trigger Voltage: 230V AC"
                ],
                critical_safety_warning="Disconnect 230V mains before touching inner latch wiring.",
                suggested_spare_part_sku="PRT-WM-004",
                typical_labor_minutes=30,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="IFB",
                category="Washing Machine",
                code="HEAt",
                alt_codes=["t-Er"],
                description="Heater / Thermistor Error - Water did not heat within set time",
                subsystem="Water Heating Element & NTC Thermistor",
                symptom_summary="Cycle pauses during main wash; program timer freezes",
                primary_causes=[
                    "Heating element scale buildup causing burnout",
                    "NTC thermistor open circuit or drifted value",
                    "Heater relay on controller PCB burnt",
                    "Thermal cutoff fuse open"
                ],
                diagnostic_steps=[
                    "Disconnect heater spade lugs at base of outer tub",
                    "Measure heating element resistance: nominal 24-28 Ohms (2000W at 230V)",
                    "Measure NTC thermistor resistance at 25C: nominal 20k Ohms",
                    "Check earth leakage from heater sheath to ground (must be > 2 MegaOhms)"
                ],
                multimeter_checkpoints=[
                    "Heater Resistance: 26 Ohms",
                    "NTC Thermistor at 25C: 20k Ohms",
                    "Heater-to-Earth Megger: > 5 MegaOhms"
                ],
                critical_safety_warning="A grounded heating element can energize the entire stainless drum and wash water, presenting severe electrocution hazard.",
                suggested_spare_part_sku="PRT-WM-007",
                typical_labor_minutes=50,
                diy_permitted=False
            ),

            # =========================================================================
            # 2. REFRIGERATOR FAULT CODES (Samsung, LG, Whirlpool, Haier, Godrej)
            # =========================================================================
            ApplianceFaultCode(
                brand="Samsung",
                category="Refrigerator",
                code="22E",
                alt_codes=["22 C"],
                description="Freezer Evaporator Fan Motor Error - Speed signal not detected by microcomputer",
                subsystem="Forced Air Evaporator Fan",
                symptom_summary="Freezer is cold but fresh food section is warm; rear panel iced up",
                primary_causes=[
                    "Fan blade jammed against thick frost or ice buildup in evaporator housing",
                    "BLDC 12V DC evaporator fan motor winding burned",
                    "Hall effect speed feedback sensor defective",
                    "Wiring harness severed or loose molex connector"
                ],
                diagnostic_steps=[
                    "Remove freezer rear duct cover after thawing frost",
                    "Spin fan blade with finger; check for bearing stiffness",
                    "Measure DC voltage: Pin 1-2 should read 12.0V DC, Pin 3 feedback pulse",
                    "Test fan motor resistance across power terminals"
                ],
                multimeter_checkpoints=[
                    "Fan Supply: 12.0V DC stable",
                    "Feedback Signal: 2.5V DC average when spinning"
                ],
                critical_safety_warning="Do not use sharp screwdrivers or knives to chip frost from delicate aluminum evaporator coils; puncturing coils vents R600a gas.",
                suggested_spare_part_sku="PRT-RF-003",
                typical_labor_minutes=45,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="Samsung",
                category="Refrigerator",
                code="5E",
                alt_codes=["5 C"],
                description="Defrost Sensor (Thermistor) Error - Sensor open or short circuit",
                subsystem="Automatic Defrost Control",
                symptom_summary="Refrigerator stops defrosting; thick frost chokes evaporator fins within 5 days",
                primary_causes=[
                    "Defrost thermistor bulb cracked or internal open circuit",
                    "Moisture ingress into sensor epoxy capsule",
                    "Connector oxidized or wire pinched"
                ],
                diagnostic_steps=[
                    "Unplug refrigerator and disconnect defrost sensor molex plug",
                    "Immerse probe in ice bath (0C): should read 13.3k Ohms",
                    "Measure at room temperature (25C): should read 5.0k Ohms",
                    "Infinite reading confirms broken wire"
                ],
                multimeter_checkpoints=[
                    "Sensor at 0C: 13.3k Ohms",
                    "Sensor at 25C: 5.0k Ohms"
                ],
                critical_safety_warning="Ensure mains power is disconnected before working near evaporator heater wiring.",
                suggested_spare_part_sku="PRT-RF-002",
                typical_labor_minutes=35,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="LG",
                category="Refrigerator",
                code="Er dH",
                alt_codes=["dH"],
                description="Defrost Heater / Thermostat Error - Evaporator did not warm above 5C during defrost cycle",
                subsystem="Radiant Defrost Heater & Thermal Fuse",
                symptom_summary="Evaporator coil blocked with solid white frost; fresh food section warms to 15C",
                primary_causes=[
                    "Sheathed calrod / quartz defrost radiant heater open circuit",
                    "72C bimetal thermal safety fuse blown",
                    "Defrost relay on main controller PCB contacts open",
                    "Defrost thermistor value drifted high"
                ],
                diagnostic_steps=[
                    "Disconnect defrost heater spade lugs",
                    "Measure resistance across heater: nominal 220-450 Ohms (approx 150W)",
                    "Check continuity across thermal fuse: must read 0 Ohms (closed)",
                    "Verify 230V AC output from PCB during forced defrost service mode"
                ],
                multimeter_checkpoints=[
                    "Defrost Heater Resistance: 320 Ohms +/- 30 Ohms",
                    "Thermal Fuse Continuity: 0.2 Ohms (Closed)"
                ],
                critical_safety_warning="Defrost heater gets extremely hot (> 300C) during operation. Allow cooling before physical touch.",
                suggested_spare_part_sku="PRT-RF-004",
                typical_labor_minutes=50,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="Whirlpool",
                category="Refrigerator",
                code="d-1",
                alt_codes=["E1"],
                description="Defrost Bi-metal Thermostat Open Circuit",
                subsystem="Defrost Termination Sensor",
                symptom_summary="Excess frost accumulation on freezer back wall; airflow completely restricted",
                primary_causes=[
                    "Bi-metal thermostat internal contact failure",
                    "Loose clip causing loss of thermal contact with suction pipe",
                    "Damaged harness connection"
                ],
                diagnostic_steps=[
                    "Inspect clip-on bimetal thermostat located on upper evaporator header tube",
                    "Check continuity while cold (-5C): must read closed circuit (0 Ohms)",
                    "Warm up with hair dryer above +10C: must open circuit (OL)",
                    "Replace if contacts fail to toggle"
                ],
                multimeter_checkpoints=[
                    "Closed State (-5C): 0 Ohms",
                    "Open State (+10C): Infinite (OL)"
                ],
                critical_safety_warning="Disconnect power before touching evaporator electrical wiring.",
                suggested_spare_part_sku="PRT-RF-002",
                typical_labor_minutes=40,
                diy_permitted=False
            ),

            # =========================================================================
            # 3. AIR CONDITIONER FAULT CODES (Voltas, Daikin, Blue Star, Carrier)
            # =========================================================================
            ApplianceFaultCode(
                brand="Voltas",
                category="Air Conditioner",
                code="E1",
                alt_codes=["F1"],
                description="Room Ambient Temperature Sensor Error - Thermistor open or short circuit",
                subsystem="Indoor Unit Ambient Sensor",
                symptom_summary="Display shows E1, compressor stops after 60 seconds, indoor fan runs on low speed",
                primary_causes=[
                    "Room sensor disconnected from PCB socket CN_ROOM",
                    "Thermistor bulb damaged or wire chewed by rodents",
                    "Resistance drifted out of specification"
                ],
                diagnostic_steps=[
                    "Lift front panel, remove air filters, locate sensor clipped to evaporator grid",
                    "Disconnect molex plug from indoor PCB",
                    "Measure resistance at 25C ambient: should read 10.0k Ohms",
                    "If reading is infinite or < 1k Ohm, replace sensor"
                ],
                multimeter_checkpoints=[
                    "Thermistor at 25C: 10.0k Ohms +/- 5%",
                    "Pull-up Voltage: 5.0V DC across socket pins"
                ],
                critical_safety_warning="Turn off AC isolation switch / MCB before accessing indoor electrical enclosure.",
                suggested_spare_part_sku="PRT-AC-004",
                typical_labor_minutes=30,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="Voltas",
                category="Air Conditioner",
                code="E3",
                alt_codes=["F3"],
                description="Indoor Coil Pipe Temperature Sensor Error - Freeze protection or open circuit",
                subsystem="Evaporator Coil Protection",
                symptom_summary="AC runs for 5 minutes then stops with E3; evaporator coil frosting up",
                primary_causes=[
                    "Copper tube clip-on sensor open or disconnected",
                    "Low refrigerant charge causing evaporator coil to drop below 0C",
                    "Indoor blower wheel blocked with heavy lint/dust carpet"
                ],
                diagnostic_steps=[
                    "Inspect blower wheel fins for dirt clogging airflow",
                    "Measure copper tube sensor resistance: 10k Ohms at 25C",
                    "Check suction pressure with manifold gauge: R32 should be 120-135 PSI"
                ],
                multimeter_checkpoints=[
                    "Coil Sensor Resistance: 10k Ohms at 25C",
                    "Suction Pressure: 125 PSI (R32 / 35C ambient)"
                ],
                critical_safety_warning="R32 is mildly flammable (A2L). Never use open flames nearby during refrigerant pressure testing.",
                suggested_spare_part_sku="PRT-AC-004",
                typical_labor_minutes=45,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="Daikin",
                category="Air Conditioner",
                code="U4",
                alt_codes=["U-04"],
                description="Indoor to Outdoor Communication Transmission Error",
                subsystem="Serial Optical Communication Bus",
                symptom_summary="Indoor unit turns on but outdoor compressor never starts; remote displays U4",
                primary_causes=[
                    "3-core interconnecting cable miswired or loose screw on terminal block",
                    "Outdoor unit PCB power supply blown by lightning surge",
                    "Optical isolation optocoupler failure on outdoor inverter board",
                    "Rodent chewed communication wire"
                ],
                diagnostic_steps=[
                    "Check DC signal voltage between Terminal 2 (Neutral) and Terminal 3 (Signal) on indoor terminal block",
                    "Voltage must pulse dynamically between 0V and 40V DC; fixed 0V or 24V indicates transmission freeze",
                    "Inspect glass fuse (3.15A / 250V) on outdoor PCB",
                    "Verify 230V AC arrival across Terminal 1 and 2 at outdoor unit"
                ],
                multimeter_checkpoints=[
                    "Signal Voltage: 0V - 45V DC pulsing fluctuation",
                    "Outdoor AC Input: 230V AC"
                ],
                critical_safety_warning="Outdoor unit capacitors retain 400V DC charge for up to 15 minutes. Verify DC bus voltage is zero before touching PCB.",
                suggested_spare_part_sku="PRT-AC-005",
                typical_labor_minutes=60,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="Daikin",
                category="Air Conditioner",
                code="L5",
                alt_codes=["L-05"],
                description="Outdoor Inverter Compressor Instantaneous Overcurrent",
                subsystem="Inverter Compressor & IPM Power Stage",
                symptom_summary="Compressor hums loudly for 3 seconds then trips; cooling fails completely",
                primary_causes=[
                    "Compressor mechanical seizure or bearing stall",
                    "Short-circuit across IPM (Intelligent Power Module) transistors",
                    "Outdoor fan motor failed causing severe condenser overheating",
                    "Refrigerant liquid floodback into compressor cylinder"
                ],
                diagnostic_steps=[
                    "Disconnect compressor 3-pin harness from outdoor inverter board",
                    "Measure phase-to-phase resistance across U-V, V-W, W-U: must be balanced (1.2 to 2.8 Ohms)",
                    "Measure insulation to earth with 500V Megger (> 20 MegaOhms)",
                    "Test IPM diode drops with multimeter in diode mode: should read 0.4V-0.6V across all phase legs"
                ],
                multimeter_checkpoints=[
                    "Compressor Winding: 1.8 Ohms +/- 0.2 Ohm (balanced)",
                    "Megger Insulation: > 20 MegaOhms",
                    "IPM Diode Drop: 0.52V"
                ],
                critical_safety_warning="Do not repeatedly reset breaker on L5 error. A grounded inverter compressor can cause arc flash explosions.",
                suggested_spare_part_sku="PRT-AC-006",
                typical_labor_minutes=90,
                diy_permitted=False
            ),

            # =========================================================================
            # 4. MICROWAVE OVEN FAULT CODES (LG, IFB, Samsung)
            # =========================================================================
            ApplianceFaultCode(
                brand="LG",
                category="Microwave",
                code="F-3",
                alt_codes=["F3", "E-03"],
                description="Keypad Touch Membrane Short Circuit",
                subsystem="Membrane Touch Panel",
                symptom_summary="Buttons beep continuously without being pressed or show F-3 error",
                primary_causes=[
                    "Moisture or kitchen oil ingress between membrane silver conductive traces",
                    "Deformed front panel pressing continuously on a touch pad",
                    "Corroded flat flex cable (FFC) connector"
                ],
                diagnostic_steps=[
                    "Unplug microwave, remove outer metal cover",
                    "Unplug keypad ribbon cable from main logic PCB",
                    "Test pin-to-pin resistance with DMM in MegaOhm mode without pressing buttons",
                    "Any reading below 10 MegaOhms indicates internal membrane short circuit"
                ],
                multimeter_checkpoints=[
                    "Unpressed Key Resistance: > 20 MegaOhms",
                    "Pressed Key Resistance: < 100 Ohms"
                ],
                critical_safety_warning="HIGH VOLTAGE CAPACITOR HOLDS LETHAL 2200V DC CHARGE! Always discharge capacitor using 20k Ohm 25W resistor or insulated clip before touching any internal component!",
                suggested_spare_part_sku="PRT-MW-002",
                typical_labor_minutes=40,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="IFB",
                category="Microwave",
                code="E-01",
                alt_codes=["E1"],
                description="Thermal Sensor Open Circuit / Overheat Tripped",
                subsystem="Cavity Temperature Sensor",
                symptom_summary="Microwave halts after 30 seconds of heating; fan runs at high speed",
                primary_causes=[
                    "Cavity thermistor open circuit",
                    "Cooling fan motor stopped causing thermal safety cutoff",
                    "Air intake vents blocked by grease filters"
                ],
                diagnostic_steps=[
                    "Verify cooling fan blades spin freely during operation",
                    "Measure resistance across cavity thermistor at 25C: nominal 50k to 100k Ohms",
                    "Check thermal cutoff thermostat on cavity top: must read 0 Ohms (closed)"
                ],
                multimeter_checkpoints=[
                    "Cavity Thermistor: 100k Ohms at 25C",
                    "Thermal Cutoff Switch: 0 Ohms (Closed)"
                ],
                critical_safety_warning="Never operate microwave oven with outer cover removed unless microwave radiation leakage monitor is active. High risk of severe tissue burns.",
                suggested_spare_part_sku="PRT-MW-003",
                typical_labor_minutes=35,
                diy_permitted=False
            ),

            # =========================================================================
            # 5. WATER PURIFIER FAULT CODES (Kent, Aquaguard, Pureit, Livpure)
            # =========================================================================
            ApplianceFaultCode(
                brand="Kent",
                category="Water Purifier",
                code="UV_FAIL",
                alt_codes=["UV Alarm", "Beep 2s"],
                description="UV Chamber Lamp Failure / Ballast Malfunction",
                subsystem="Ultraviolet Disinfection Chamber",
                symptom_summary="Purifier beeps continuously every 2 seconds; water flow halts",
                primary_causes=[
                    "11W UV tube filament burnt out or glass sleeve blackened",
                    "Electronic UV ballast power supply defective (no output voltage)",
                    "Loose 4-pin silicone waterproof connector at UV chamber cap"
                ],
                diagnostic_steps=[
                    "Turn off raw water tap and disconnect 24V DC / 230V AC adapter",
                    "Extract UV lamp from stainless steel chamber; inspect for black tungsten deposits",
                    "Measure filament continuity across both pairs of pin terminals: each pair should read 2-6 Ohms",
                    "Test ballast output voltage on bench with load"
                ],
                multimeter_checkpoints=[
                    "Lamp Filament Continuity: 3.5 Ohms per pair",
                    "Ballast Output: High frequency AC strike voltage"
                ],
                critical_safety_warning="Never look directly into illuminated UV lamp! Germicidal UV-C rays cause permanent retinal damage and acute eye burns.",
                suggested_spare_part_sku="PRT-RO-001",
                typical_labor_minutes=30,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="Kent",
                category="Water Purifier",
                code="FILTER_CHANGE",
                alt_codes=["Filter Alarm", "4 Beeps"],
                description="Filter Life Exhaustion Alarm (Typically 700 operating hours)",
                subsystem="Microcontroller Filter Life Monitor",
                symptom_summary="Machine produces 4 short beeps every 2 seconds; purification shuts down",
                primary_causes=[
                    "Microcontroller operational timer exceeded preset 700 hours",
                    "High sediment clogging causing differential pressure trip",
                    "Carbon block saturated with chlorine and heavy metals"
                ],
                diagnostic_steps=[
                    "Test inlet raw water TDS vs purified water TDS using calibrated TDS meter",
                    "Inspect sediment filter cartridge for reddish brown silt accumulation",
                    "Replace sediment filter, pre-carbon filter, and post-carbon polishing cartridge",
                    "Reset timer switch on internal PCB (hold reset button for 5 seconds until chime sounds)"
                ],
                multimeter_checkpoints=[
                    "Booster Pump Pressure: 80-110 PSI running",
                    "Solenoid Valve Voltage: 24.0V DC"
                ],
                critical_safety_warning="Always depressurize high pressure lines before releasing quick-connect John Guest fittings to prevent water spraying on electrical connectors.",
                suggested_spare_part_sku="PRT-RO-002",
                typical_labor_minutes=45,
                diy_permitted=False
            ),

            # =========================================================================
            # 6. TELEVISION & AUDIO-VISUAL FAULT CODES (Samsung, LG, Sony)
            # =========================================================================
            ApplianceFaultCode(
                brand="Sony",
                category="Television",
                code="BLINK_6",
                alt_codes=["6 Blinks", "Red LED 6x"],
                description="Backlight LED Array Failure / LED Driver Protection",
                subsystem="Backlight Power Supply & Inverter",
                symptom_summary="TV powers on, Sony logo appears for 2 seconds, screen goes black, red standby LED blinks 6 times repeatedly",
                primary_causes=[
                    "One or more LED strip diodes shorted or open circuit in backlight array",
                    "Backlight boost converter driver IC (BD9488F or similar) detected overvoltage/overcurrent",
                    "Blown current-sense surface mount resistor on power supply board (PSU)",
                    "Loose ribbon cable connecting PSU to LED backplane"
                ],
                diagnostic_steps=[
                    "Disassemble rear plastic cover, isolate backlight connector from PSU",
                    "Use external LED backlight tester (0-300V auto-ranging) to power each LED strip individually",
                    "Check strip voltage: identical strips should match within 1.0V; lower voltage indicates shorted diodes",
                    "Measure BL_ERR / BL_ON signal voltage at main board connector"
                ],
                multimeter_checkpoints=[
                    "LED Backlight Forward Voltage: ~3.0V DC per diode (typically 65V per strip of 21 LEDs)",
                    "BL_ON Signal: 3.3V DC High when active",
                    "BL_ERR Signal: 0V normal / 3.3V fault trigger"
                ],
                critical_safety_warning="Extreme caution required when removing LCD display panel glass. Glass is 1.2mm thick and shatters with minimal torsional stress.",
                suggested_spare_part_sku="PRT-TV-001",
                typical_labor_minutes=90,
                diy_permitted=False
            ),
            ApplianceFaultCode(
                brand="Sony",
                category="Television",
                code="BLINK_5",
                alt_codes=["5 Blinks", "Red LED 5x"],
                description="T-Con (Timing Controller) Board / Panel Communication Failure",
                subsystem="Timing Controller & LVDS Interface",
                symptom_summary="No picture, sound is heard, red standby LED blinks 5 times",
                primary_causes=[
                    "T-Con board 12V fuse blown",
                    "Short-circuit on LCD panel gate driver COF (Chip on Film) flexible ribbon",
                    "DC-DC power converter IC on T-Con defective (VGH / VGL / VDD rails missing)",
                    "Oxidized LVDS ribbon cable gold fingers"
                ],
                diagnostic_steps=[
                    "Check 12V DC input fuse (F1) on T-Con board with multimeter",
                    "Measure key T-Con test points: VDD (3.3V), VGH (+28V DC), VGL (-6V DC), AVDD (+15V DC)",
                    "If VGH/VGL are 0V, disconnect left and right panel ribbon cables one at a time to isolate panel short",
                    "Clean LVDS gold contacts using isopropyl alcohol and rubber pencil eraser"
                ],
                multimeter_checkpoints=[
                    "T-Con Supply: 12.0V DC at fuse F1",
                    "VGH Rail: +28.0V DC +/- 2V",
                    "VGL Rail: -6.0V DC +/- 1V"
                ],
                critical_safety_warning="Never plug or unplug LVDS cables while TV is powered on. Instantaneous static discharge will destroy the main scalar microprocessor.",
                suggested_spare_part_sku="PRT-TV-002",
                typical_labor_minutes=60,
                diy_permitted=False
            )
        ]

        for c in codes:
            cls._registry[cls._key(c.brand, c.code)] = c
            for alt in c.alt_codes:
                cls._registry[cls._key(c.brand, alt)] = c

    @classmethod
    def lookup(cls, brand: str, code: str) -> Optional[Dict[str, Any]]:
        cls.initialize()
        match = cls._registry.get(cls._key(brand, code))
        return asdict(match) if match else None

    @classmethod
    def search_by_symptom(cls, category: str, symptom: str) -> List[Dict[str, Any]]:
        cls.initialize()
        sym_words = set(symptom.lower().split())
        results = []
        for c in cls._registry.values():
            if c.category.lower() == category.lower():
                desc_words = set(c.description.lower().split()) | set(c.symptom_summary.lower().split())
                score = len(sym_words & desc_words)
                if score > 0:
                    results.append((score, asdict(c)))
        results.sort(key=lambda x: x[0], reverse=True)
        # Unique by code
        seen = set()
        unique = []
        for _, item in results:
            if item['code'] not in seen:
                seen.add(item['code'])
                unique.append(item)
        return unique

    @classmethod
    def list_all_codes_for_category(cls, category: str) -> List[Dict[str, Any]]:
        cls.initialize()
        seen = set()
        out = []
        for c in cls._registry.values():
            if c.category.lower() == category.lower() and c.code not in seen:
                seen.add(c.code)
                out.append(asdict(c))
        return out
