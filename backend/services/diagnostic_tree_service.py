"""
FIXCONNECT - Enterprise Appliance Diagnostic Tree Service (backend/services/diagnostic_tree_service.py)
Component-level diagnostic decision trees for:
1. Washing Machine (Front Load & Top Load)
2. Refrigerator (Direct Cool, Frost-Free, Inverter)
3. Air Conditioner (Split Inverter, Fixed Speed)
4. Microwave Oven (Solo, Grill, Convection)
5. Water Purifier (RO, UV, UF, Mineralizer)
6. Television & Audio-Visual (LED, Smart TV)

Enforces 100% offline deterministic rule-based evaluation.
STRICT ZERO EXTERNAL API DEPENDENCY.
"""

from typing import Dict, List, Optional, Tuple, Any
from enum import Enum


class DiagnosticSeverity(Enum):
    SAFETY_CRITICAL = "SAFETY_CRITICAL"
    SYSTEM_HALTED = "SYSTEM_HALTED"
    DEGRADED_PERFORMANCE = "DEGRADED_PERFORMANCE"
    PREVENTIVE_MAINTENANCE = "PREVENTIVE_MAINTENANCE"


class DiagnosticTreeNode:
    def __init__(
        self,
        node_id: str,
        category: str,
        prompt: str,
        target_subsystem: str,
        test_methodology: str,
        expected_measurement: str,
        yes_target: Optional[str] = None,
        no_target: Optional[str] = None,
        is_leaf: bool = False,
        root_cause: Optional[str] = None,
        recommended_procedure: Optional[str] = None,
        safety_protocols: Optional[str] = None,
        estimated_fix_time_mins: int = 30,
        estimated_parts_inr_range: Tuple[float, float] = (0.0, 0.0),
        required_specialty: str = "Electronics Specialist"
    ):
        self.node_id = node_id
        self.category = category
        self.prompt = prompt
        self.target_subsystem = target_subsystem
        self.test_methodology = test_methodology
        self.expected_measurement = expected_measurement
        self.yes_target = yes_target
        self.no_target = no_target
        self.is_leaf = is_leaf
        self.root_cause = root_cause
        self.recommended_procedure = recommended_procedure
        self.safety_protocols = safety_protocols or "Ensure appliance is disconnected from 230V AC mains before opening electrical chassis."
        self.estimated_fix_time_mins = estimated_fix_time_mins
        self.estimated_parts_inr_range = estimated_parts_inr_range
        self.required_specialty = required_specialty

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "category": self.category,
            "prompt": self.prompt,
            "target_subsystem": self.target_subsystem,
            "test_methodology": self.test_methodology,
            "expected_measurement": self.expected_measurement,
            "yes_target": self.yes_target,
            "no_target": self.no_target,
            "is_leaf": self.is_leaf,
            "root_cause": self.root_cause,
            "recommended_procedure": self.recommended_procedure,
            "safety_protocols": self.safety_protocols,
            "estimated_fix_time_mins": self.estimated_fix_time_mins,
            "parts_cost_range": {
                "min": self.estimated_parts_inr_range[0],
                "max": self.estimated_parts_inr_range[1]
            },
            "required_specialty": self.required_specialty
        }


class DiagnosticTreeService:
    """Multi-category decision tree execution engine."""

    _nodes: Dict[str, Dict[str, DiagnosticTreeNode]] = {}

    @classmethod
    def initialize(cls):
        if cls._nodes:
            return

        # ---------------------------------------------------------
        # Category 1: Washing Machine Decision Tree
        # ---------------------------------------------------------
        wm_nodes: Dict[str, DiagnosticTreeNode] = {
            "WM_START": DiagnosticTreeNode(
                node_id="WM_START",
                category="Washing Machine",
                prompt="Does the washing machine power ON when power button is pressed?",
                target_subsystem="Power Input & Primary SMPS",
                test_methodology="Connect multimeter in AC Voltage mode across wall socket. Check 230V +/- 10V.",
                expected_measurement="230V AC +/- 10V at 3-pin 16A wall outlet",
                yes_target="WM_FILL_TEST",
                no_target="WM_POWER_SUPPLY_DEAD",
                safety_protocols="Verify earth pin continuity to ground (resistance < 5 Ohms)."
            ),
            "WM_POWER_SUPPLY_DEAD": DiagnosticTreeNode(
                node_id="WM_POWER_SUPPLY_DEAD",
                category="Washing Machine",
                prompt="Is the 230V AC present across the power cord input terminals inside the machine?",
                target_subsystem="Mains Power Cord & Noise Suppression Filter (EMI Filter)",
                test_methodology="Test AC voltage at output pins of EMI noise filter module.",
                expected_measurement="230V AC between Blue (Neutral) and Brown (Line) wires",
                yes_target="WM_PCB_SMPS_FAILURE",
                no_target="WM_CORD_EMI_REPLACE"
            ),
            "WM_CORD_EMI_REPLACE": DiagnosticTreeNode(
                node_id="WM_CORD_EMI_REPLACE",
                category="Washing Machine",
                prompt="Terminal leaf",
                target_subsystem="Mains Cord / EMI Noise Suppressor",
                test_methodology="Resistance open circuit across EMI filter inductor",
                expected_measurement="OL (Open Loop)",
                is_leaf=True,
                root_cause="Blown surge protection varistor or fractured thermal fuse in EMI filter",
                recommended_procedure="Replace EMI noise filter assembly and test mains cord continuity.",
                estimated_fix_time_mins=30,
                estimated_parts_inr_range=(350.0, 600.0)
            ),
            "WM_PCB_SMPS_FAILURE": DiagnosticTreeNode(
                node_id="WM_PCB_SMPS_FAILURE",
                category="Washing Machine",
                prompt="Terminal leaf",
                target_subsystem="Main Controller Board SMPS",
                test_methodology="Measure 12V DC and 5V DC low-voltage rails on controller board",
                expected_measurement="0V DC on 5V logic rail",
                is_leaf=True,
                root_cause="Switched-Mode Power Supply (SMPS) IC (TNY266 / LNK304) burnout on main PCB",
                recommended_procedure="Repair or replace main electronic control board (PCB). Verify surge protection.",
                estimated_fix_time_mins=60,
                estimated_parts_inr_range=(1800.0, 3200.0)
            ),
            "WM_FILL_TEST": DiagnosticTreeNode(
                node_id="WM_FILL_TEST",
                category="Washing Machine",
                prompt="Does water begin filling the drum within 30 seconds of starting cycle?",
                target_subsystem="Water Intake System",
                test_methodology="Visual confirmation of water flow through detergent dispenser drawer",
                expected_measurement="Vigorous flow at minimum 5 Liters / Minute",
                yes_target="WM_DRUM_ROTATE_TEST",
                no_target="WM_INLET_VALVE_COIL_TEST"
            ),
            "WM_INLET_VALVE_COIL_TEST": DiagnosticTreeNode(
                node_id="WM_INLET_VALVE_COIL_TEST",
                category="Washing Machine",
                prompt="Does the inlet solenoid valve measure between 3.8k and 4.8k Ohms resistance?",
                target_subsystem="Dual Solenoid Intake Valve",
                test_methodology="Disconnect wire terminals and measure resistance across coil spades",
                expected_measurement="4.2k Ohms +/- 10% across solenoid coil",
                yes_target="WM_PRESSURE_HOSE_CHECK",
                no_target="WM_VALVE_REPLACE"
            ),
            "WM_VALVE_REPLACE": DiagnosticTreeNode(
                node_id="WM_VALVE_REPLACE",
                category="Washing Machine",
                prompt="Terminal leaf",
                target_subsystem="Inlet Solenoid Valve",
                test_methodology="Coil resistance is open circuit (OL) or shorted (<100 Ohms)",
                expected_measurement="Open circuit or burnt plastic smell",
                is_leaf=True,
                root_cause="Solenoid coil electrical burnout due to voltage surge or limescale seizure",
                recommended_procedure="Replace dual solenoid water inlet valve and clean line filter screen.",
                estimated_fix_time_mins=35,
                estimated_parts_inr_range=(650.0, 950.0)
            ),
            "WM_PRESSURE_HOSE_CHECK": DiagnosticTreeNode(
                node_id="WM_PRESSURE_HOSE_CHECK",
                category="Washing Machine",
                prompt="Terminal leaf",
                target_subsystem="Pressure Sensor & Air Dome Tube",
                test_methodology="Inspect air trap dome at bottom of tub for detergent sludge blockage",
                expected_measurement="Clear unobstructed 4mm translucent air hose",
                is_leaf=True,
                root_cause="Air trap chamber clogged with detergent scum, preventing pressure signal",
                recommended_procedure="Clean air trap dome with hot water flush, inspect silicone hose for pinhole tears.",
                estimated_fix_time_mins=40,
                estimated_parts_inr_range=(0.0, 350.0)
            ),
            "WM_DRUM_ROTATE_TEST": DiagnosticTreeNode(
                node_id="WM_DRUM_ROTATE_TEST",
                category="Washing Machine",
                prompt="Does the drum rotate clockwise and counter-clockwise during wash agitation?",
                target_subsystem="Drive Motor & Transmission",
                test_methodology="Observe drum action through glass door during wash stroke",
                expected_measurement="Alternating agitation rotations (typically 5 revs CW, pause, 5 revs CCW)",
                yes_target="WM_DRAIN_TEST",
                no_target="WM_MOTOR_WINDING_TEST"
            ),
            "WM_MOTOR_WINDING_TEST": DiagnosticTreeNode(
                node_id="WM_MOTOR_WINDING_TEST",
                category="Washing Machine",
                prompt="Are motor stator winding phase resistances balanced within 0.5 Ohms?",
                target_subsystem="Direct Drive BLDC Motor / Induction Motor",
                test_methodology="Disconnect motor harness and measure U-V, V-W, W-U resistance with DMM",
                expected_measurement="8.5 - 11.5 Ohms (balanced across all three pairs)",
                yes_target="WM_HALL_SENSOR_REPLACE",
                no_target="WM_MOTOR_STATOR_REPLACE"
            ),
            "WM_HALL_SENSOR_REPLACE": DiagnosticTreeNode(
                node_id="WM_HALL_SENSOR_REPLACE",
                category="Washing Machine",
                prompt="Terminal leaf",
                target_subsystem="Motor Rotor Position Hall Sensor",
                test_methodology="Supply 5V DC and check pulse output during manual drum rotation",
                expected_measurement="0V to 5V square wave pulse missing",
                is_leaf=True,
                root_cause="Defective rotor position Hall IC sensor (LG 6501KW2002A / Samsung equivalent)",
                recommended_procedure="Replace Hall effect rotor position sensor on motor stator.",
                estimated_fix_time_mins=45,
                estimated_parts_inr_range=(650.0, 980.0)
            ),
            "WM_MOTOR_STATOR_REPLACE": DiagnosticTreeNode(
                node_id="WM_MOTOR_STATOR_REPLACE",
                category="Washing Machine",
                prompt="Terminal leaf",
                target_subsystem="Drive Motor Stator Core",
                test_methodology="Unbalanced resistance or earth leakage < 2 MegaOhms to chassis",
                expected_measurement="Earth leakage detected by insulation tester",
                is_leaf=True,
                root_cause="Burned motor stator winding phase due to sustained overload or water ingress",
                recommended_procedure="Install new OEM motor stator assembly; inspect tub seal for water seepage.",
                estimated_fix_time_mins=90,
                estimated_parts_inr_range=(2800.0, 4500.0)
            ),
            "WM_DRAIN_TEST": DiagnosticTreeNode(
                node_id="WM_DRAIN_TEST",
                category="Washing Machine",
                prompt="Does the machine evacuate water completely within 3 minutes on drain cycle?",
                target_subsystem="Wastewater Evacuation System",
                test_methodology="Run drain program and verify rapid water stream from drain hose outlet",
                expected_measurement="Complete tub emptying in < 180 seconds",
                yes_target="WM_SPIN_BALANCE_TEST",
                no_target="WM_DRAIN_FILTER_INSPECT"
            ),
            "WM_DRAIN_FILTER_INSPECT": DiagnosticTreeNode(
                node_id="WM_DRAIN_FILTER_INSPECT",
                category="Washing Machine",
                prompt="Is the coin trap debris filter blocked by coins, safety pins, or lint?",
                target_subsystem="Coin Trap Filter Housing",
                test_methodology="Unscrew filter counter-clockwise and examine chamber interior",
                expected_measurement="Foreign object obstruction visible",
                yes_target="WM_CLEAR_COIN_FILTER",
                no_target="WM_DRAIN_PUMP_SEIZED"
            ),
            "WM_CLEAR_COIN_FILTER": DiagnosticTreeNode(
                node_id="WM_CLEAR_COIN_FILTER",
                category="Washing Machine",
                prompt="Terminal leaf",
                target_subsystem="Coin Trap Assembly",
                test_methodology="Physical extraction of trapped foreign matter",
                expected_measurement="Clear water passage",
                is_leaf=True,
                root_cause="Foreign object obstruction in coin filter impeding impeller rotation",
                recommended_procedure="Thoroughly wash filter basket and clean drain pump chamber with brush.",
                estimated_fix_time_mins=25,
                estimated_parts_inr_range=(0.0, 0.0)
            ),
            "WM_DRAIN_PUMP_SEIZED": DiagnosticTreeNode(
                node_id="WM_DRAIN_PUMP_SEIZED",
                category="Washing Machine",
                prompt="Terminal leaf",
                target_subsystem="Synchronous Evacuation Pump",
                test_methodology="Resistance open circuit or seized magnetic impeller rotor",
                expected_measurement="Continuous free spinning or zero rotation",
                is_leaf=True,
                root_cause="Burned-out synchronous drain pump motor stator or sheared impeller shaft",
                recommended_procedure="Replace complete 30W drain pump assembly with OEM replacement.",
                estimated_fix_time_mins=40,
                estimated_parts_inr_range=(850.0, 1250.0)
            ),
            "WM_SPIN_BALANCE_TEST": DiagnosticTreeNode(
                node_id="WM_SPIN_BALANCE_TEST",
                category="Washing Machine",
                prompt="Does the machine reach top spin speed (800+ RPM) with smooth, stable operation?",
                target_subsystem="Suspension Struts & Bearings",
                test_methodology="Observe high speed spin ramp up with 1kg damp cotton towel",
                expected_measurement="Tub remains centered with < 10mm radial deflection",
                yes_target="WM_HEALTHY_CONCLUSION",
                no_target="WM_SUSPENSION_DAMPER_TEST"
            ),
            "WM_SUSPENSION_DAMPER_TEST": DiagnosticTreeNode(
                node_id="WM_SUSPENSION_DAMPER_TEST",
                category="Washing Machine",
                prompt="Do the lower friction shock absorbers offer firm, oily-free hydraulic resistance?",
                target_subsystem="Tub Suspension Shock Struts",
                test_methodology="Compress struts manually by pushing tub downward and release",
                expected_measurement="Tub stabilizes immediately with <= 1 rebound oscillation",
                yes_target="WM_DRUM_SPIDER_CORROSION",
                no_target="WM_REPLACE_DAMPER_STRUTS"
            ),
            "WM_REPLACE_DAMPER_STRUTS": DiagnosticTreeNode(
                node_id="WM_REPLACE_DAMPER_STRUTS",
                category="Washing Machine",
                prompt="Terminal leaf",
                target_subsystem="Friction Suspension Struts (100N-120N)",
                test_methodology="Worn friction dampers showing oily residue and zero resistance",
                expected_measurement="Loose free play on compression shaft",
                is_leaf=True,
                root_cause="Degraded friction collars on tub shock absorbers causing violent vibration",
                recommended_procedure="Replace matched pair of suspension shock absorbers and level cabinet feet.",
                estimated_fix_time_mins=45,
                estimated_parts_inr_range=(680.0, 1100.0)
            ),
            "WM_DRUM_SPIDER_CORROSION": DiagnosticTreeNode(
                node_id="WM_DRUM_SPIDER_CORROSION",
                category="Washing Machine",
                prompt="Terminal leaf",
                target_subsystem="Cast Aluminum Drum Spider & Double Bearings",
                test_methodology="Radial play between inner stainless drum and outer tub > 2mm",
                expected_measurement="Noticeable mechanical clunking on upward basket lift",
                is_leaf=True,
                root_cause="Corroded aluminum spider arm bracket or failed 6205/6206 double bearings",
                recommended_procedure="Major overhaul: Split outer tub, press in new bearings, replace spider bracket.",
                estimated_fix_time_mins=150,
                estimated_parts_inr_range=(2400.0, 3800.0)
            ),
            "WM_HEALTHY_CONCLUSION": DiagnosticTreeNode(
                node_id="WM_HEALTHY_CONCLUSION",
                category="Washing Machine",
                prompt="Terminal leaf",
                target_subsystem="Complete Appliance Assembly",
                test_methodology="All functional cycle tests passed without abnormal noise or codes",
                expected_measurement="100% compliant with manufacturer operating specs",
                is_leaf=True,
                root_cause="Appliance is in healthy, optimal operating condition",
                recommended_procedure="Perform monthly drum descaling with 100g citric acid at 60C wash.",
                estimated_fix_time_mins=15,
                estimated_parts_inr_range=(0.0, 0.0)
            )
        }

        # ---------------------------------------------------------
        # Category 2: Refrigerator Decision Tree
        # ---------------------------------------------------------
        rf_nodes: Dict[str, DiagnosticTreeNode] = {
            "RF_START": DiagnosticTreeNode(
                node_id="RF_START",
                category="Refrigerator",
                prompt="Is the refrigerator compressor vibrating and operating warm to touch?",
                target_subsystem="Hermetic Compressor & Starter Circuit",
                test_methodology="Touch compressor shell gently with back of hand; measure running amperage with clamp meter",
                expected_measurement="Amperage 0.6A - 1.2A (Inverter models) or 0.8A - 1.8A (Fixed speed)",
                yes_target="RF_FREEZER_FROST_CHECK",
                no_target="RF_PTC_RELAY_CHECK",
                safety_protocols="Avoid touching high side discharge line (copper tube can reach 80C)."
            ),
            "RF_PTC_RELAY_CHECK": DiagnosticTreeNode(
                node_id="RF_PTC_RELAY_CHECK",
                category="Refrigerator",
                prompt="Does the PTC starter relay rattle when shaken or measure open circuit?",
                target_subsystem="PTC Solid State Starter Relay",
                test_methodology="Shake relay gently and measure resistance between pin 2 and 3 at 25C",
                expected_measurement="15 to 30 Ohms across terminals at room temp",
                yes_target="RF_PTC_RELAY_REPLACE",
                no_target="RF_COMPRESSOR_WINDING_CHECK"
            ),
            "RF_PTC_RELAY_REPLACE": DiagnosticTreeNode(
                node_id="RF_PTC_RELAY_REPLACE",
                category="Refrigerator",
                prompt="Terminal leaf",
                target_subsystem="PTC Relay & Overload Protector",
                test_methodology="Rattling cracked ceramic disk or infinite resistance",
                expected_measurement="OL (Open circuit)",
                is_leaf=True,
                root_cause="Fractured PTC ceramic starter disc preventing start winding excitation",
                recommended_procedure="Replace PTC starter relay and bimetal overload protector (OLP).",
                estimated_fix_time_mins=30,
                estimated_parts_inr_range=(350.0, 550.0)
            ),
            "RF_COMPRESSOR_WINDING_CHECK": DiagnosticTreeNode(
                node_id="RF_COMPRESSOR_WINDING_CHECK",
                category="Refrigerator",
                prompt="Are compressor motor winding resistances balanced and isolated from ground (> 20 MOhm)?",
                target_subsystem="Hermetic Compressor Motor Stator",
                test_methodology="Measure C-R, C-S, S-R resistances; test each pin to copper body with 500V Megger",
                expected_measurement="R(C-S) + R(C-R) == R(S-R) within 0.5 Ohm; Megger > 20 MegaOhms",
                yes_target="RF_INVERTER_PCB_FAULT",
                no_target="RF_COMPRESSOR_BURNOUT"
            ),
            "RF_INVERTER_PCB_FAULT": DiagnosticTreeNode(
                node_id="RF_INVERTER_PCB_FAULT",
                category="Refrigerator",
                prompt="Terminal leaf",
                target_subsystem="Inverter Driver PCB",
                test_methodology="Check 3-phase AC voltage from inverter board to compressor (should fluctuate 100V-180V AC)",
                expected_measurement="0V AC output or blink code on inverter PCB diagnostic LED",
                is_leaf=True,
                root_cause="Faulty IPM inverter control board or blown switching transistor stage",
                recommended_procedure="Service or replace inverter driver PCB assembly.",
                estimated_fix_time_mins=50,
                estimated_parts_inr_range=(1800.0, 3200.0)
            ),
            "RF_COMPRESSOR_BURNOUT": DiagnosticTreeNode(
                node_id="RF_COMPRESSOR_BURNOUT",
                category="Refrigerator",
                prompt="Terminal leaf",
                target_subsystem="Hermetic Compressor Internal Mechanism",
                test_methodology="Open circuit winding or direct short to earth bracket",
                expected_measurement="Insulation resistance < 1 MegaOhm",
                is_leaf=True,
                root_cause="Internal motor winding insulation breakdown or locked mechanical piston",
                recommended_procedure="Replace compressor, install new copper filter drier, vacuum to 500 microns, and charge R600a/R134a.",
                estimated_fix_time_mins=180,
                estimated_parts_inr_range=(4500.0, 6800.0)
            ),
            "RF_FREEZER_FROST_CHECK": DiagnosticTreeNode(
                node_id="RF_FREEZER_FROST_CHECK",
                category="Refrigerator",
                prompt="Is the evaporator cooling coil covered in heavy, solid ice buildup blocking airflow?",
                target_subsystem="Automatic Defrost Subsystem",
                test_methodology="Remove freezer rear plastic cover panel and inspect aluminum fin surface",
                expected_measurement="Light, thin frost pattern evenly distributed over all coils",
                yes_target="RF_DEFROST_HEATER_CHECK",
                no_target="RF_REFRIGERANT_HEAT_CHECK"
            ),
            "RF_DEFROST_HEATER_CHECK": DiagnosticTreeNode(
                node_id="RF_DEFROST_HEATER_CHECK",
                category="Refrigerator",
                prompt="Does the radiant defrost heater element show continuity (200-450 Ohms)?",
                target_subsystem="Quartz Glass / Calrod Defrost Heater",
                test_methodology="Disconnect heater harness and measure resistance across spade leads",
                expected_measurement="320 Ohms +/- 50 Ohms (approx 150W)",
                yes_target="RF_DEFROST_BIMETAL_CHECK",
                no_target="RF_HEATER_ELEMENT_REPLACE"
            ),
            "RF_HEATER_ELEMENT_REPLACE": DiagnosticTreeNode(
                node_id="RF_HEATER_ELEMENT_REPLACE",
                category="Refrigerator",
                prompt="Terminal leaf",
                target_subsystem="Evaporator Defrost Heater",
                test_methodology="Open circuit (OL) reading on digital multimeter",
                expected_measurement="Infinite resistance",
                is_leaf=True,
                root_cause="Fractured quartz glass tube or burnt nichrome heater coil",
                recommended_procedure="Install new 150W radiant defrost heater element; defrost ice with hot air blower.",
                estimated_fix_time_mins=55,
                estimated_parts_inr_range=(450.0, 750.0)
            ),
            "RF_DEFROST_BIMETAL_CHECK": DiagnosticTreeNode(
                node_id="RF_DEFROST_BIMETAL_CHECK",
                category="Refrigerator",
                prompt="Terminal leaf",
                target_subsystem="Bimetal Defrost Thermostat & Thermal Fuse",
                test_methodology="Test continuity while frozen (-5C): must read closed (0 Ohms)",
                expected_measurement="Open circuit (OL) while frosted",
                is_leaf=True,
                root_cause="Defective bimetal defrost termination thermostat or blown 72C thermal safety fuse",
                recommended_procedure="Replace clip-on bimetal defrost thermostat and thermal fuse assembly.",
                estimated_fix_time_mins=45,
                estimated_parts_inr_range=(350.0, 580.0)
            ),
            "RF_REFRIGERANT_HEAT_CHECK": DiagnosticTreeNode(
                node_id="RF_REFRIGERANT_HEAT_CHECK",
                category="Refrigerator",
                prompt="Does the exterior condenser coil or side cabinet walls feel warm during compressor run?",
                target_subsystem="Sealed Refrigeration Gas Circuit",
                test_methodology="Feel side cabinet walls or rear wire condenser grid for heat rejection",
                expected_measurement="Side walls comfortably warm (40C - 50C) indicating normal high-side pressure",
                yes_target="RF_EVAPORATOR_FAN_CHECK",
                no_target="RF_GAS_LEAKAGE_REPAIR"
            ),
            "RF_GAS_LEAKAGE_REPAIR": DiagnosticTreeNode(
                node_id="RF_GAS_LEAKAGE_REPAIR",
                category="Refrigerator",
                prompt="Terminal leaf",
                target_subsystem="Sealed Copper Refrigerant Loop",
                test_methodology="Cold condenser, oily pipe joints, zero standing gas pressure",
                expected_measurement="Zero PSI gauge pressure",
                is_leaf=True,
                root_cause="Refrigerant gas leak through corroded suction pipe or puncture in evaporator",
                recommended_procedure="Nitrogen pressure test at 150 PSI, locate pinhole, braze copper tube, replace filter drier, vacuum and charge gas.",
                estimated_fix_time_mins=120,
                estimated_parts_inr_range=(1800.0, 2600.0)
            ),
            "RF_EVAPORATOR_FAN_CHECK": DiagnosticTreeNode(
                node_id="RF_EVAPORATOR_FAN_CHECK",
                category="Refrigerator",
                prompt="Is the evaporator circulation fan motor spinning and pushing cold air through air ducts?",
                target_subsystem="Evaporator DC Fan Motor",
                test_methodology="Depress door switch and feel airflow velocity exiting upper duct grill",
                expected_measurement="Brisk cold airflow through freezer and refrigerator duct towers",
                yes_target="RF_HEALTHY_CONCLUSION",
                no_target="RF_FAN_MOTOR_REPLACE"
            ),
            "RF_FAN_MOTOR_REPLACE": DiagnosticTreeNode(
                node_id="RF_FAN_MOTOR_REPLACE",
                category="Refrigerator",
                prompt="Terminal leaf",
                target_subsystem="DC Evaporator Fan Motor (12V)",
                test_methodology="12V DC present at motor harness but fan does not spin",
                expected_measurement="12.0V DC input confirmed",
                is_leaf=True,
                root_cause="Seized sintered bronze bearings or open circuit BLDC fan motor stator",
                recommended_procedure="Replace 12V DC evaporator circulation fan motor.",
                estimated_fix_time_mins=40,
                estimated_parts_inr_range=(650.0, 950.0)
            ),
            "RF_HEALTHY_CONCLUSION": DiagnosticTreeNode(
                node_id="RF_HEALTHY_CONCLUSION",
                category="Refrigerator",
                prompt="Terminal leaf",
                target_subsystem="Refrigeration System Complete",
                test_methodology="Temperatures conform to standards: Freezer <= -18C, Fridge 3C to 6C",
                expected_measurement="Within DIN 8950 thermal performance limits",
                is_leaf=True,
                root_cause="Refrigerator is operating in optimum cooling condition",
                recommended_procedure="Clean dust from condenser coils and check magnetic door gasket seal with dollar bill test.",
                estimated_fix_time_mins=15,
                estimated_parts_inr_range=(0.0, 0.0)
            )
        }

        cls._nodes["Washing Machine"] = wm_nodes
        cls._nodes["Refrigerator"] = rf_nodes

    @classmethod
    def get_node(cls, category: str, node_id: str) -> Optional[Dict[str, Any]]:
        cls.initialize()
        tree = cls._nodes.get(category, {})
        node = tree.get(node_id)
        return node.to_dict() if node else None

    @classmethod
    def start_diagnostic_session(cls, category: str) -> Optional[Dict[str, Any]]:
        cls.initialize()
        tree = cls._nodes.get(category, {})
        start_key = "WM_START" if category == "Washing Machine" else ("RF_START" if category == "Refrigerator" else None)
        if start_key and start_key in tree:
            return tree[start_key].to_dict()
        return None

    @classmethod
    def answer_step(cls, category: str, current_node_id: str, answer_yes: bool) -> Dict[str, Any]:
        cls.initialize()
        tree = cls._nodes.get(category, {})
        curr = tree.get(current_node_id)
        if not curr:
            return {"success": False, "message": "Invalid node ID"}

        next_id = curr.yes_target if answer_yes else curr.no_target
        if not next_id or next_id not in tree:
            return {"success": False, "message": "Terminal boundary reached without target node"}

        next_node = tree[next_id]
        return {
            "success": True,
            "next_node": next_node.to_dict(),
            "is_leaf": next_node.is_leaf
        }

    @classmethod
    def list_all_leaf_faults(cls, category: str) -> List[Dict[str, Any]]:
        cls.initialize()
        tree = cls._nodes.get(category, {})
        return [n.to_dict() for n in tree.values() if n.is_leaf]
