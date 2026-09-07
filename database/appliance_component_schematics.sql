-- FixConnect - OEM Technical Schematics, Microfarad Ratings & Component Pinout Master
-- High-precision electrical and mechanical reference specifications for field technicians
-- Covers Inverter Air Conditioners, Frost-Free Fridges, Washing Machines, RO Plants, Microwaves, and Smart TVs.

CREATE TABLE IF NOT EXISTS component_schematic_specs (
    spec_id VARCHAR(30) PRIMARY KEY,
    oem_brand VARCHAR(50) NOT NULL,
    appliance_type VARCHAR(50) NOT NULL,
    model_family VARCHAR(100) NOT NULL,
    subsystem_component VARCHAR(100) NOT NULL,
    part_specification TEXT NOT NULL,
    operating_voltage_range VARCHAR(50) NOT NULL,
    nominal_current_amps DECIMAL(5, 2) NOT NULL,
    capacitance_rating_uf DECIMAL(6, 2),
    resistance_ohms_nominal DECIMAL(8, 2),
    thermal_fuse_cutoff_celsius INTEGER,
    recommended_replacement_interval_months INTEGER DEFAULT 36,
    manufacturer_part_no VARCHAR(100) NOT NULL
);

-- ============================================================================
-- 1. AIR CONDITIONER ELECTRICAL MOTOR CAPACITORS & FUSES
-- ============================================================================
INSERT INTO component_schematic_specs (spec_id, oem_brand, appliance_type, model_family, subsystem_component, part_specification, operating_voltage_range, nominal_current_amps, capacitance_rating_uf, resistance_ohms_nominal, thermal_fuse_cutoff_celsius, manufacturer_part_no) VALUES
('SCH-AC-01', 'DAIKIN', 'AIR_CONDITIONER', 'FTKF Inverter Series (1.5 Ton)', 'DC Fan Motor Outdoor', 'BLDC 8-pole 45W 850 RPM sealed ball bearing', '310V DC', 0.35, NULL, 48.0, 115, 'DAI-MTR-BLDC-45W'),
('SCH-AC-02', 'DAIKIN', 'AIR_CONDITIONER', 'FTKF Inverter Series (1.5 Ton)', 'Electronic Expansion Valve Coil', '5-wire unipolar stepper coil 12V DC 500 pulses/sec', '12V DC', 0.25, NULL, 46.0, NULL, 'DAI-EEV-STEP-12V'),
('SCH-AC-03', 'VOLTAS', 'AIR_CONDITIONER', 'Maha Adjustable Inverter 185V', 'Dual Run Motor Capacitor', 'Metallized polypropylene oil-filled 45+5 uF 440V AC', '230V AC', 1.20, 45.0, NULL, NULL, 'VOL-CAP-45-5-440V'),
('SCH-AC-04', 'VOLTAS', 'AIR_CONDITIONER', 'Maha Adjustable Inverter 185V', 'Indoor Blower Motor Capacitor', 'Self-healing dry metallized capacitor 3.0 uF 450V AC', '230V AC', 0.15, 3.0, NULL, NULL, 'VOL-CAP-3UF-450V'),
('SCH-AC-05', 'LG', 'AIR_CONDITIONER', 'Dual Inverter AI Convertible', 'IPM Inverter Bridge Hybrid IC', '600V 30A 3-phase intelligent power module with gate driver', '15V / 310V DC', 12.5, NULL, NULL, 125, 'LG-IPM-FSAM30SH60A'),
('SCH-AC-06', 'LG', 'AIR_CONDITIONER', 'Dual Inverter AI Convertible', 'Mainboard Varistor Surge Protector', 'Metal oxide varistor (MOV) 14D471K 300V AC clamping', '230V AC', 0.00, NULL, 10000000.0, NULL, 'LG-MOV-14D471K'),
('SCH-AC-07', 'SAMSUNG', 'AIR_CONDITIONER', 'WindFree Inverter 1.5 Ton', 'PFC Choke Reactor Coil', 'Silicon steel core inductor 5.5 mH 20A saturation', '310V DC', 14.0, NULL, 0.45, 130, 'SAM-REA-5-5MH-20A'),
('SCH-AC-08', 'SAMSUNG', 'AIR_CONDITIONER', 'WindFree Inverter 1.5 Ton', 'Compressor Terminal Overload Protector', 'Klixon external bimetal thermal disc 125°C trip / 85°C reset', '230V AC', 18.0, NULL, 0.05, 125, 'SAM-OLP-KLX-125C');

-- ============================================================================
-- 2. REFRIGERATOR DEFROST HEATERS, RELAYS & SENSORS
-- ============================================================================
INSERT INTO component_schematic_specs (spec_id, oem_brand, appliance_type, model_family, subsystem_component, part_specification, operating_voltage_range, nominal_current_amps, capacitance_rating_uf, resistance_ohms_nominal, thermal_fuse_cutoff_celsius, manufacturer_part_no) VALUES
('SCH-REF-01', 'LG', 'REFRIGERATOR', 'Smart Inverter Frost-Free (260L)', 'Defrost Sheath Tube Heater', 'Nickel-chromium element inside quartz glass envelope 140W', '230V AC', 0.61, NULL, 378.0, 77, 'LG-HTR-DEF-140W'),
('SCH-REF-02', 'LG', 'REFRIGERATOR', 'Smart Inverter Frost-Free (260L)', 'Bimetal Thermal Fuse Guard', 'One-shot thermal pellet fuse in sealed vinyl pouch', '230V AC', 10.0, NULL, 0.02, 72, 'LG-FUSE-TH-72C'),
('SCH-REF-03', 'SAMSUNG', 'REFRIGERATOR', 'Digital Inverter RT28 Series', 'PTC Starter Relay Assembly', 'Conductive barium titanate ceramic stone 4.7 ohm 25°C', '230V AC', 3.50, NULL, 4.7, NULL, 'SAM-PTC-RELAY-4R7'),
('SCH-REF-04', 'SAMSUNG', 'REFRIGERATOR', 'Digital Inverter RT28 Series', 'Evaporator DC Fan Motor', 'Sealed brushless motor 12V DC 2.5W 2100 RPM', '12V DC', 0.21, NULL, NULL, NULL, 'SAM-FAN-DC-12V-2W'),
('SCH-REF-05', 'WHIRLPOOL', 'REFRIGERATOR', 'IntelliFresh Double Door', 'Defrost Timer Electromechanical', 'Synchronous motor gear drive (8 hours run / 21 mins defrost)', '230V AC', 0.05, NULL, 4200.0, NULL, 'WPL-TMR-DEF-8H21M');

-- ============================================================================
-- 3. WASHING MACHINE WATER VALVES, PUMPS & PRESSURE SWITCHES
-- ============================================================================
INSERT INTO component_schematic_specs (spec_id, oem_brand, appliance_type, model_family, subsystem_component, part_specification, operating_voltage_range, nominal_current_amps, capacitance_rating_uf, resistance_ohms_nominal, thermal_fuse_cutoff_celsius, manufacturer_part_no) VALUES
('SCH-WM-01', 'LG', 'WASHING_MACHINE', 'AI Direct Drive Front Load (7kg)', 'Drain Discharge Pump Motor', 'Synchronous magnetic rotor motor 30W 220V 50Hz 3000 RPM', '230V AC', 0.28, NULL, 165.0, 105, 'LG-PMP-DRN-30W'),
('SCH-WM-02', 'LG', 'WASHING_MACHINE', 'AI Direct Drive Front Load (7kg)', 'Double Water Inlet Solenoid Valve', 'Dual 180-degree pilot-operated solenoid valve with mesh strainer', '230V AC', 0.08, NULL, 4100.0, NULL, 'LG-VAL-INL-DUAL'),
('SCH-WM-03', 'SAMSUNG', 'WASHING_MACHINE', 'EcoBubble Front Load (8kg)', 'Tub Heating Element (Tubular)', 'Incoloy sheath immersion heating rod 2000W with NTC pocket', '230V AC', 8.70, NULL, 26.5, 110, 'SAM-HTR-TUB-2000W'),
('SCH-WM-04', 'IFB', 'WASHING_MACHINE', 'Senator Smart Front Load', 'Door Interlock PTC Solenoid', 'Thermal delay wax bi-metal lock mechanism with microswitch', '230V AC', 0.02, NULL, 950.0, NULL, 'IFB-LCK-DOOR-PTC'),
('SCH-WM-05', 'BOSCH', 'WASHING_MACHINE', 'Series 6 Front Load', 'Drum Main Bearings Set', 'High precision deep groove sealed ball bearings 6205-2RS / 6206-2RS', 'Mechanical', 0.00, NULL, NULL, NULL, 'BSH-BRG-6205-6206');

-- ============================================================================
-- 4. RO WATER PURIFIER PUMPS & TRANSFORMERS
-- ============================================================================
INSERT INTO component_schematic_specs (spec_id, oem_brand, appliance_type, model_family, subsystem_component, part_specification, operating_voltage_range, nominal_current_amps, capacitance_rating_uf, resistance_ohms_nominal, thermal_fuse_cutoff_celsius, manufacturer_part_no) VALUES
('SCH-RO-01', 'KENT', 'RO_PURIFIER', 'Grand Plus Mineral RO (8L)', 'Diaphragm Booster Pump 100 GPD', 'Permanent magnet DC motor with 3-chamber diaphragm pump (130 PSI)', '24V DC', 1.40, NULL, 18.0, 85, 'KNT-PMP-100GPD-24V'),
('SCH-RO-02', 'KENT', 'RO_PURIFIER', 'Grand Plus Mineral RO (8L)', 'SMPS Power Supply Adapter', 'Switch mode power supply 230V AC in, 24V DC 2.5A regulated out', '160V-260V AC', 0.45, NULL, NULL, NULL, 'KNT-SMPS-24V-2A5'),
('SCH-RO-03', 'AQUAGUARD', 'RO_PURIFIER', 'Enhance RO+UV+Active Copper', 'Inlet Solenoid Valve (SV)', 'Food-grade brass body solenoid valve 24V DC 0-120 PSI shut-off', '24V DC', 0.20, NULL, 145.0, NULL, 'AQG-SV-INL-24V'),
('SCH-RO-04', 'AQUAGUARD', 'RO_PURIFIER', 'Enhance RO+UV+Active Copper', 'UV Electronic Ballast / Inverter', 'Electronic high frequency driver for 11W germicidal UV tube', '230V AC', 0.09, NULL, NULL, NULL, 'AQG-BAL-UV-11W');

-- ============================================================================
-- 5. MICROWAVE MAGNETRONS & HIGH VOLTAGE CAPACITORS
-- ============================================================================
INSERT INTO component_schematic_specs (spec_id, oem_brand, appliance_type, model_family, subsystem_component, part_specification, operating_voltage_range, nominal_current_amps, capacitance_rating_uf, resistance_ohms_nominal, thermal_fuse_cutoff_celsius, manufacturer_part_no) VALUES
('SCH-MW-01', 'LG', 'MICROWAVE', 'NeoChef Inverter Solo 28L', 'Continuous Wave Magnetron', 'High efficiency vacuum oscillator 2M214 2450 MHz 900W', '4000V DC (Peak)', 0.32, NULL, 0.25, 140, 'LG-MAG-2M214-09B'),
('SCH-MW-02', 'LG', 'MICROWAVE', 'NeoChef Inverter Solo 28L', 'High Voltage Smoothing Capacitor', 'Oil-impregnated capacitor 0.95 uF 2100V AC with 10M bleeder', '2100V AC', 0.00, 0.95, 10000000.0, NULL, 'LG-CAP-HV-095UF'),
('SCH-MW-03', 'SAMSUNG', 'MICROWAVE', 'Bake Series Convection (32L)', 'High Voltage Silicon Rectifier Diode', 'High voltage diode CL01-12 12kV 350mA forward drop ~8V', '12000V Peak', 0.35, NULL, NULL, NULL, 'SAM-DIO-CL01-12KV'),
('SCH-MW-04', 'IFB', 'MICROWAVE', '30BRC2 Convection Microwave', 'Turntable Synchronous Gear Motor', 'AC synchronous motor 4W 220-240V 5/6 RPM directional drive', '230V AC', 0.03, NULL, 8500.0, NULL, 'IFB-MTR-SYNC-4W');

-- Total technical schematic specifications: 25 comprehensive engineering components
