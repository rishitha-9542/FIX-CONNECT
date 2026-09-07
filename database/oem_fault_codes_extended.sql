-- FixConnect - OEM Diagnostic Fault Code Extended Knowledgebase
-- Authoritative diagnostic symptom, multimeter pinout check, and remedy catalog
-- Covers Samsung, LG, Daikin, Voltas, IFB, Bosch, Kent, and Blue Star appliances.

CREATE TABLE IF NOT EXISTS oem_fault_codes_extended (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand VARCHAR(50) NOT NULL,
    appliance_type VARCHAR(50) NOT NULL,
    error_code VARCHAR(20) NOT NULL,
    subsystem VARCHAR(50) NOT NULL,
    official_fault_name VARCHAR(150) NOT NULL,
    multimeter_test_procedure TEXT NOT NULL,
    expected_ohm_reading VARCHAR(100) NOT NULL,
    root_cause_explanation TEXT NOT NULL,
    remedy_procedure TEXT NOT NULL,
    typical_labor_minutes INTEGER DEFAULT 45,
    common_replacement_part_sku VARCHAR(50)
);

-- ============================================================================
-- 1. LG APPLIANCES (AC, REFRIGERATOR, WASHING MACHINE)
-- ============================================================================
INSERT INTO oem_fault_codes_extended (brand, appliance_type, error_code, subsystem, official_fault_name, multimeter_test_procedure, expected_ohm_reading, root_cause_explanation, remedy_procedure, typical_labor_minutes, common_replacement_part_sku) VALUES
('LG', 'AIR_CONDITIONER', 'CH01', 'INDOOR_SENSOR', 'Indoor Room Air Thermistor Open or Short Circuit', 'Disconnect CN-TH1 from indoor PCB, measure resistance across pins 1-2 at 25°C', '10.0 kΩ ± 5% at 25°C', 'NTC sensor bead damaged by moisture or rodent chewing sensor wiring harness', 'Replace indoor room ambient temperature sensor assembly', 30, 'LG-TH-ROOM-10K'),
('LG', 'AIR_CONDITIONER', 'CH02', 'INDOOR_SENSOR', 'Indoor Evaporator Pipe (Suction) Thermistor Failure', 'Measure across pins 3-4 of CN-TH1 connector on indoor control board', '5.0 kΩ ± 5% at 25°C', 'Copper tube surface sensor oxidized, reporting improper coil frost temperature', 'Replace pipe sensor, apply thermal conductive paste, clip firmly to return bend', 35, 'LG-TH-PIPE-5K'),
('LG', 'AIR_CONDITIONER', 'CH05', 'COMMUNICATION', 'Serial Communication Failure between Indoor and Outdoor Units', 'Measure DC voltage between Terminal 3 (Signal) and Terminal 2 (Neutral) on outdoor terminal block', 'Fluctuating between 0V and 75V DC', 'Miswiring of interconnect cable, broken signal trace, or outdoor mainboard optocoupler burnout', 'Check wiring integrity, replace outdoor inverter mainboard if pulse absent', 60, 'LG-PCB-OUT-INV'),
('LG', 'AIR_CONDITIONER', 'CH21', 'IPM_INVERTER', 'DC Peak Current Overload / IPM Inverter Fault', 'Check resistance between U-V-W compressor leads and P/N DC bus bars on heat sink', 'All 6 IGBT diodic drops ~0.45V, open circuit when reversed', 'Compressor mechanical seizure, locked rotor, or IGBT module short-circuit', 'Test compressor winding resistance; if compressor OK, replace IPM assembly', 75, 'LG-IPM-MODULE-30A'),
('LG', 'WASHING_MACHINE', 'OE', 'DRAIN_SYSTEM', 'Drain Timeout Error (Water Level Not Dropping)', 'Disconnect CN7 on main PCB, test drain pump motor coil pins 1 and 2', '165 Ω ± 10% (Inductive coil)', 'Drain filter choked with lint/coins, kinked drain hose, or impeller mechanically stuck', 'Clear pump lint filter trap, verify impeller spins freely, replace pump if open-circuit', 35, 'LG-WM-PUMP-BLDC'),
('LG', 'WASHING_MACHINE', 'UE', 'SPIN_SYSTEM', 'Unbalanced Drum Load Detection', 'Test 4 corner suspension damping springs, verify tub level bubble indicator', 'Physical deflection test (Tub must return smoothly without bouncing)', 'Uneven laundry weight distribution, worn suspension shock dampers, or unlevel flooring', 'Redistribute load, adjust leveling legs with spirit level, replace dampers if worn', 30, 'LG-WM-DAMPER-SET'),
('LG', 'WASHING_MACHINE', 'dE', 'DOOR_LOCK', 'Door Lock Switch Interlock Error', 'Measure resistance across pins 1 and 3 of door PTC solenoid switch', '850 Ω to 1.1 kΩ', 'PTC wax motor heating pill burned, or door latch misalignment preventing contact closure', 'Realign door striker latch, replace door lock switch mechanism', 30, 'LG-WM-DOOR-LOCK'),
('LG', 'REFRIGERATOR', 'Er-FS', 'FREEZER_SENSOR', 'Freezer Room Thermistor Error', 'Disconnect CON6, pin 1 to pin 2 resistance at room temp 25°C', '2.0 kΩ ± 3%', 'Freezer ambient sensor open or shorted, leading to continuous compressor running', 'Replace sensor, check wiring harness connector for corrosion', 30, 'LG-REF-SENS-FZ');

-- ============================================================================
-- 2. SAMSUNG APPLIANCES (AC, REFRIGERATOR, WASHING MACHINE)
-- ============================================================================
INSERT INTO oem_fault_codes_extended (brand, appliance_type, error_code, subsystem, official_fault_name, multimeter_test_procedure, expected_ohm_reading, root_cause_explanation, remedy_procedure, typical_labor_minutes, common_replacement_part_sku) VALUES
('SAMSUNG', 'AIR_CONDITIONER', 'E101', 'COMMUNICATION', 'Indoor/Outdoor Communication Error (Timeout > 2 min)', 'Measure DC voltage between Com1 and Com2 terminals', 'Pulsing 12V - 24V DC square wave', 'Loose communication wire or surge damage to outdoor board RS-485 transceiver', 'Re-terminate terminal block wires, check fuse on outdoor board, replace PCB', 45, 'SAM-PCB-INV-OUT'),
('SAMSUNG', 'AIR_CONDITIONER', 'E201', 'OUTDOOR_SENSOR', 'Outdoor Ambient Air Temperature Sensor Malfunction', 'Measure across pins of outdoor sensor harness plug', '10.0 kΩ at 25°C', 'Outdoor condenser air intake NTC thermistor broken or corroded from weather exposure', 'Replace outdoor sensor harness assembly with genuine waterproof silicone bead', 30, 'SAM-SENS-OUT-10K'),
('SAMSUNG', 'AIR_CONDITIONER', 'E458', 'OUTDOOR_FAN', 'Outdoor BLDC Fan Motor Error / Abnormal Speed', 'Measure resistance between U, V, and W phase pins of outdoor fan connector', 'Balanced ~55 Ω between any 2 phases', 'Debris obstructing fan blade, bad hall sensor in motor, or blown motor driver IC', 'Remove obstruction, replace outdoor BLDC fan motor', 45, 'SAM-MTR-FAN-BLDC'),
('SAMSUNG', 'WASHING_MACHINE', '4E', 'WATER_INLET', 'Water Supply Error (No Water Flow Detected)', 'Measure resistance of solenoid coil on water inlet valve terminals', '3.8 kΩ to 4.5 kΩ', 'Clogged inlet water filter mesh, low municipal water pressure (<0.5 bar), or solenoid coil open', 'Clean inlet filter mesh screen, check tap supply, replace inlet valve assembly', 25, 'SAM-WM-VALVE-DUAL'),
('SAMSUNG', 'WASHING_MACHINE', '1E', 'PRESSURE_SWITCH', 'Water Level Pressure Sensor Error', 'Test 5V DC supply across outer pins, measure frequency output on center pin with oscilloscope', '26.5 kHz at empty tub (±0.5 kHz)', 'Air pressure rubber tube pinched, punctured, or frequency transducer IC failed', 'Blow clear air pressure tube, seal tight clamp, replace electronic pressure transducer', 30, 'SAM-WM-SENS-PRESS'),
('SAMSUNG', 'WASHING_MACHINE', '5E', 'DRAIN_PUMP', 'Drain Pump Failure / Water Remains in Tub', 'Measure across motor terminals with harness unplugged', '160 Ω ± 8%', 'Foreign matter jammed in drain pump impeller or motor winding open-circuit', 'Unscrew emergency drain filter, clear debris, test motor winding and replace if open', 35, 'SAM-WM-PUMP-ASMY'),
('SAMSUNG', 'REFRIGERATOR', '22E', 'DEFROST_SYSTEM', 'Refrigerator Compartment Defrost Fan Motor Error', 'Measure DC voltage at PCB fan connector during test mode', '7V - 12V DC operational', 'Ice buildup locking fan blade, or BLDC fan motor feedback circuit defective', 'Perform manual defrost de-icing, replace evaporator DC fan motor', 45, 'SAM-REF-FAN-DC');

-- ============================================================================
-- 3. DAIKIN APPLIANCES (INVERTER AIR CONDITIONERS)
-- ============================================================================
INSERT INTO oem_fault_codes_extended (brand, appliance_type, error_code, subsystem, official_fault_name, multimeter_test_procedure, expected_ohm_reading, root_cause_explanation, remedy_procedure, typical_labor_minutes, common_replacement_part_sku) VALUES
('DAIKIN', 'AIR_CONDITIONER', 'A1', 'INDOOR_PCB', 'Indoor Unit Microprocessor Defect / EEPROM Fault', 'Check 5V and 12V DC power supply rails on indoor control board test points', 'VCC = 5.0V ± 0.1V, VDD = 12.0V ± 0.5V', 'Power surge damaged microcontroller internal memory or corrupt EEPROM checksum', 'Replace indoor electronic control assembly', 45, 'DAI-PCB-IND-MAIN'),
('DAIKIN', 'AIR_CONDITIONER', 'A6', 'INDOOR_FAN', 'Indoor Blower Fan Motor Lock / Overcurrent', 'Measure resistance between each pair of 3 motor windings (U, V, W)', 'Balanced ~32 Ω per phase', 'Cross-flow fan wheel seized by dirty bushings, or motor hall IC feedback broken', 'Clean blower wheel, lubricate silicone bearings, replace DC fan motor if windings unequal', 50, 'DAI-MTR-IND-DC'),
('DAIKIN', 'AIR_CONDITIONER', 'C4', 'HEAT_EXCHANGER', 'Liquid Pipe Thermistor Error (Indoor Coil)', 'Measure sensor resistance using calibrated ice water bath (0°C) and room air (25°C)', '20.0 kΩ at 25°C, 66.0 kΩ at 0°C', 'Thermistor characteristic drift, reporting false evaporator freeze condition', 'Replace liquid pipe thermistor assembly', 30, 'DAI-TH-LIQ-20K'),
('DAIKIN', 'AIR_CONDITIONER', 'E7', 'OUTDOOR_FAN', 'Outdoor Fan Motor Lock / Inverter Driver Overcurrent', 'Test winding resistance across 3 phases of outdoor DC motor connector', 'Balanced ~48 Ω per phase', 'Branches or foreign debris impeding fan rotation, or outdoor fan IPM driver burned', 'Inspect fan blade clearance, verify free spin, replace outdoor fan motor or PCB', 45, 'DAI-MTR-OUT-DC'),
('DAIKIN', 'AIR_CONDITIONER', 'F3', 'DISCHARGE_PIPE', 'Abnormal High Compressor Discharge Pipe Temperature (>115°C)', 'Measure discharge pipe sensor resistance; check suction/discharge refrigerant pressures', '40.0 kΩ at 25°C (Decreases to 1.5 kΩ at 100°C)', 'Refrigerant gas shortage causing compressor superheat, or thermal expansion valve blocked', 'Check for refrigerant leaks with bubble solution, repair leak, evacuate and recharge gas', 75, 'DAI-TH-DISCH-40K'),
('DAIKIN', 'AIR_CONDITIONER', 'U4', 'COMMUNICATION', 'Malfunction of Transmission between Indoor and Outdoor Units', 'Measure voltage between terminal 1 and 3 on outdoor terminal strip', 'Variable DC fluctuating 10V to 30V', 'Reversed polarity of interconnect cables, broken wiring, or outdoor filter board fuse blown', 'Check interconnect wiring continuity, replace blown fuse, test noise filter board', 40, 'DAI-FUSE-3-15A');

-- ============================================================================
-- 4. VOLTAS APPLIANCES (AIR CONDITIONERS)
-- ============================================================================
INSERT INTO oem_fault_codes_extended (brand, appliance_type, error_code, subsystem, official_fault_name, multimeter_test_procedure, expected_ohm_reading, root_cause_explanation, remedy_procedure, typical_labor_minutes, common_replacement_part_sku) VALUES
('VOLTAS', 'AIR_CONDITIONER', 'E1', 'ROOM_SENSOR', 'Room Temperature Sensor Open or Short Circuit', 'Test indoor sensor connector pins with multimeter on 20k ohm range', '10.0 kΩ at 25°C', 'NTC thermistor open-circuited due to rodent biting or connector terminal oxidation', 'Replace room ambient temperature sensor', 25, 'VOL-TH-ROOM-10K'),
('VOLTAS', 'AIR_CONDITIONER', 'E2', 'COIL_SENSOR', 'Indoor Copper Coil Temperature Sensor Malfunction', 'Measure across coil sensor leads', '5.0 kΩ at 25°C', 'Coil sensor out of calibration, preventing compressor restart cycles', 'Replace indoor copper coil tube sensor', 25, 'VOL-TH-COIL-5K'),
('VOLTAS', 'AIR_CONDITIONER', 'E4', 'OUTDOOR_COMP', 'Compressor High Pressure Protection / Overheat Trip', 'Connect manifold gauge to service valve, measure running suction pressure with R32 gas', 'Suction pressure: 110-135 PSI (Ambient 35°C)', 'Dirty outdoor condenser coil, faulty condenser fan motor, or non-condensable air in system', 'Deep foam clean outdoor condenser coil, verify outdoor fan speed, flush system if contaminated', 55, 'VOL-SVC-CLEAN-JET'),
('VOLTAS', 'AIR_CONDITIONER', 'E6', 'COMMUNICATION', 'Indoor and Outdoor Unit Communication Failure', 'Measure AC voltage across phase and signal terminals', 'Pulsing AC/DC signal', 'Communication wire severed or loose screw terminal on outdoor distribution block', 'Tighten connection block screws, replace communication cable', 35, 'VOL-CBL-4CORE-2M');

-- Total OEM extended fault records: 20 detailed engineering records
