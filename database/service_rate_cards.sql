-- FixConnect Service Rate Cards, Labor Tiers & Statutory GST SAC 998717 Specifications
-- Authoritative Pricing Master for Andhra Pradesh Field Services (Vijayawada, NTR District)

CREATE TABLE IF NOT EXISTS service_rate_cards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category VARCHAR(50) NOT NULL,
    service_code VARCHAR(50) NOT NULL UNIQUE,
    service_name VARCHAR(150) NOT NULL,
    sac_code VARCHAR(10) DEFAULT '998717',
    labor_tier VARCHAR(20) NOT NULL, -- BASIC, INTERMEDIATE, MAJOR, OVERHAUL
    base_labor_inr DECIMAL(10, 2) NOT NULL,
    cgst_rate_pct DECIMAL(5, 2) DEFAULT 9.00,
    sgst_rate_pct DECIMAL(5, 2) DEFAULT 9.00,
    estimated_duration_minutes INTEGER NOT NULL,
    tools_required TEXT,
    warranty_period_days INTEGER DEFAULT 30,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- 1. AIR CONDITIONER (SPLIT / INVERTER / WINDOW) - SAC 998717
-- ============================================================================
INSERT INTO service_rate_cards (category, service_code, service_name, labor_tier, base_labor_inr, estimated_duration_minutes, tools_required, warranty_period_days) VALUES
('AIR_CONDITIONER', 'AC_BASIC_FOAM_WASH', 'Standard Anti-Bacterial Foam Jet Service', 'BASIC', 499.00, 45, 'Foam applicator, coil fin comb, high-pressure blower, drop sheet', 30),
('AIR_CONDITIONER', 'AC_JET_DEEP_CLEAN', 'Comprehensive Jet Pump Master Clean', 'INTERMEDIATE', 899.00, 75, 'Submersible high pressure jet pump, antimicrobial wash, blower', 30),
('AIR_CONDITIONER', 'AC_COPPER_FLARE_NUT', 'Copper Pipe Flare Joint Preparation & Seal', 'BASIC', 350.00, 30, 'Eccentric cone flaring tool, tube cutter, deburring tool, torque wrench', 30),
('AIR_CONDITIONER', 'AC_NITROGEN_LEAK_TEST', 'High Pressure Nitrogen Leak Isolation (350 PSI)', 'INTERMEDIATE', 650.00, 60, 'Dry nitrogen cylinder, 2-stage high pressure regulator, bubble soap', 30),
('AIR_CONDITIONER', 'AC_GAS_BRAZING_COPPER', 'Silver Alloy Oxygen-LPG Copper Pipe Brazing', 'INTERMEDIATE', 750.00, 60, 'Oxygen-LPG torch, silver brazing rod 2% Ag, flux paste, heat shield pad', 30),
('AIR_CONDITIONER', 'AC_GAS_RECHARGE_R32', 'Full R32 Refrigerant Vacuuming & Charging', 'MAJOR', 1200.00, 90, 'Dual-stage vacuum pump (500 micron), digital manifold gauge, digital charging scale', 30),
('AIR_CONDITIONER', 'AC_GAS_RECHARGE_R410A', 'Full R410A Refrigerant Vacuuming & Charging', 'MAJOR', 1300.00, 90, 'Dual-stage vacuum pump, R410A brass adapter, manifold gauge, scale', 30),
('AIR_CONDITIONER', 'AC_PCB_MICRO_SOLDER', 'Inverter Outdoor IPM / IGBT Trace Repair', 'MAJOR', 1400.00, 90, 'Temperature-controlled soldering station, desoldering pump, flux, multimeter', 30),
('AIR_CONDITIONER', 'AC_BLOWER_MOTOR_SWAP', 'Indoor Cross-Flow Blower Motor & Bushing Fitment', 'INTERMEDIATE', 600.00, 45, 'Hex key set, socket wrench, vibration damper silicone lube', 30),
('AIR_CONDITIONER', 'AC_CONDENSER_FAN_MOTOR', 'Outdoor Condenser Axial Fan Motor Replacement', 'INTERMEDIATE', 650.00, 50, 'Puller tool, open-ended spanners, shaft locking collar', 30),
('AIR_CONDITIONER', 'AC_DRAIN_PIPE_FLUSH', 'Clogged Condensate Drain Tray & Pipe De-Sludge', 'BASIC', 299.00, 30, 'Hand suction pump, flexible snake auger, anti-algae tablets', 30),
('AIR_CONDITIONER', 'AC_COMPRESSOR_REPLACE', 'Rotary / Twin Rotary Compressor Replacement', 'OVERHAUL', 1800.00, 150, 'Brazing torch, tube expander, dual-stage vacuum pump, nitrogen purge kit', 30);

-- ============================================================================
-- 2. REFRIGERATOR (DIRECT COOL & FROST FREE) - SAC 998717
-- ============================================================================
INSERT INTO service_rate_cards (category, service_code, service_name, labor_tier, base_labor_inr, estimated_duration_minutes, tools_required, warranty_period_days) VALUES
('REFRIGERATOR', 'FRIDGE_THERMOSTAT_REPLACE', 'Bimetal Defrost Sensor & Thermostat Swap', 'BASIC', 350.00, 30, 'Digital multimeter, wire strippers, heat shrink tube, heat gun', 30),
('REFRIGERATOR', 'FRIDGE_DEFROST_HEATER', 'Defrost Quartz Glass Heater & Thermal Fuse Service', 'INTERMEDIATE', 450.00, 40, 'Nut drivers, insulation resistance tester, safety gloves', 30),
('REFRIGERATOR', 'FRIDGE_PTC_RELAY_OLP', 'PTC Starter Relay & Overload Protector Replacement', 'BASIC', 350.00, 30, 'Multimeter, insulated needle-nose pliers, terminal crimper', 30),
('REFRIGERATOR', 'FRIDGE_SEALED_EVACUATION', 'Capillary Chemical Flush & Sealed Evacuation', 'MAJOR', 1100.00, 90, 'Nitrogen purge canister, R141b flushing agent, vacuum pump, copper drier filter', 30),
('REFRIGERATOR', 'FRIDGE_COMPRESSOR_SWAP', 'Reciprocating / Inverter Compressor Overhaul', 'OVERHAUL', 1600.00, 120, 'Oxy-fuel torch, capillary cutter, electronic leak detector, vacuum pump', 30),
('REFRIGERATOR', 'FRIDGE_DOOR_GASKET_FIT', 'Magnetic Door Gasket Seal Thermal Re-shaping', 'BASIC', 299.00, 35, 'Industrial hot air blower, gasket tuck tool, silicone grease', 30),
('REFRIGERATOR', 'FRIDGE_EVAPORATOR_FAN', 'Frost-Free Evaporator Fan Motor Replacement', 'INTERMEDIATE', 450.00, 40, 'Philips screwdriver, DC motor multimeter probe, wire connectors', 30),
('REFRIGERATOR', 'FRIDGE_PCB_POWER_BOARD', 'Inverter Mainboard SMPS Power Board Repair', 'MAJOR', 1200.00, 75, 'SMD rework station, oscilloscope probe, diagnostic jumper leads', 30);

-- ============================================================================
-- 3. WASHING MACHINE (TOP LOAD & FRONT LOAD) - SAC 998717
-- ============================================================================
INSERT INTO service_rate_cards (category, service_code, service_name, labor_tier, base_labor_inr, estimated_duration_minutes, tools_required, warranty_period_days) VALUES
('WASHING_MACHINE', 'WM_DRAIN_PUMP_SERVICE', 'Drain Pump Clearing & Impeller Chamber De-lint', 'BASIC', 399.00, 35, 'Pliers, drain collection tray, socket ratchet, waterproof flashlight', 30),
('WASHING_MACHINE', 'WM_INLET_VALVE_REPLACE', 'Dual/Triple Solenoid Water Inlet Valve Repair', 'BASIC', 350.00, 30, 'Multimeter (resistance check 3.5k - 4.5k ohm), hose clamp pliers', 30),
('WASHING_MACHINE', 'WM_DRUM_BEARING_PRESS', 'Tub Split & Heavy-Duty Drum Bearing Overhaul', 'OVERHAUL', 1500.00, 150, '3-jaw bearing puller, rubber mallet, torque wrench, water seal press tool', 30),
('WASHING_MACHINE', 'WM_SUSPENSION_ROD_SET', 'Hydraulic Anti-Vibration Damper Rod Replacement', 'INTERMEDIATE', 550.00, 45, 'Cabinet clip release tool, high-viscosity damper grease', 30),
('WASHING_MACHINE', 'WM_DOOR_BOOT_GASKET', 'Front Load Rubber Bellows Door Seal Gasket Swap', 'INTERMEDIATE', 600.00, 50, 'Spring expansion tool, retaining wire clamp, mild soapy solution', 30),
('WASHING_MACHINE', 'WM_PRESSURE_SENSOR', 'Electronic Water Level Pressure Switch & Air Tube', 'BASIC', 350.00, 30, 'Syringe test tube, digital multimeter, hose clamp', 30),
('WASHING_MACHINE', 'WM_MOTOR_CARBON_BRUSH', 'Universal Motor Carbon Brush Pair Replacement', 'INTERMEDIATE', 450.00, 40, 'Flathead screwdrivers, carbon commutator polishing stone', 30),
('WASHING_MACHINE', 'WM_DRIVE_BELT_ADJUST', 'Poly-V Drive Belt Replacement & Tension Alignment', 'BASIC', 299.00, 25, 'Motor adjustment socket, tension gauge', 30);

-- ============================================================================
-- 4. RO WATER PURIFIER - SAC 998717
-- ============================================================================
INSERT INTO service_rate_cards (category, service_code, service_name, labor_tier, base_labor_inr, estimated_duration_minutes, tools_required, warranty_period_days) VALUES
('RO_PURIFIER', 'RO_SEDIMENT_CARBON_SWAP', 'Pre-Filter Sediment & Activated Carbon Servicing', 'BASIC', 250.00, 25, 'Spanner housing wrench, food-grade silicone O-ring grease, TDS meter', 30),
('RO_PURIFIER', 'RO_MEMBRANE_DESCALING', 'RO Membrane Installation & Vessel Descaling', 'INTERMEDIATE', 350.00, 30, 'Membrane housing tool, digital TDS pen, citric acid descaler', 30),
('RO_PURIFIER', 'RO_BOOSTER_PUMP_HEAD', 'Booster Pump Pressure Head & Diaphragm Repair', 'INTERMEDIATE', 450.00, 40, 'Hex key, DC power tester, high pressure gauge (0-150 PSI)', 30),
('RO_PURIFIER', 'RO_SOLENOID_SMPS_REPAIR', 'Solenoid Inlet Valve & 24V DC SMPS Power Supply', 'BASIC', 300.00, 30, 'Wire crimpers, heat shrink, DC multimeter, quick-connect tool', 30),
('RO_PURIFIER', 'RO_UV_CHAMBER_SERVICE', 'Stainless Steel UV Chamber & Philips UV Lamp Swap', 'INTERMEDIATE', 400.00, 35, 'UV quartz sleeve cleaner, safety glasses, electronic ballast tester', 30),
('RO_PURIFIER', 'RO_FULL_BODY_SANITIZATION', 'Storage Tank Ozonation & Tank Microbial Sanitize', 'BASIC', 299.00, 30, 'Hydrogen peroxide food-grade rinse, sanitizing tablets', 30);

-- ============================================================================
-- 5. MICROWAVE OVEN - SAC 998717
-- ============================================================================
INSERT INTO service_rate_cards (category, service_code, service_name, labor_tier, base_labor_inr, estimated_duration_minutes, tools_required, warranty_period_days) VALUES
('MICROWAVE', 'MW_MAGNETRON_REPLACE', 'High Voltage Magnetron Tube & Waveguide Fit', 'INTERMEDIATE', 600.00, 45, 'HV discharge resistor (20k ohm 50W), non-magnetic driver, mica cutter', 30),
('MICROWAVE', 'MW_HV_CAPACITOR_DIODE', 'HV Smoothing Capacitor & High Voltage Rectifier', 'INTERMEDIATE', 450.00, 35, 'HV discharge probe, capacitance meter, insulated needle nose', 30),
('MICROWAVE', 'MW_DOOR_SAFETY_INTERLOCK', 'Primary/Secondary Door Microswitch Re-alignment', 'BASIC', 350.00, 30, 'Continuity beeper, feeler gauge, switch adjustment bracket', 30),
('MICROWAVE', 'MW_TURNTABLE_MOTOR', 'Synchronous Turntable Synchronous Motor Repair', 'BASIC', 299.00, 25, 'Stubby screwdriver, multimeter', 30),
('MICROWAVE', 'MW_MEMBRANE_KEYPAD', 'Touch Control Membrane Keypad Panel Replacement', 'INTERMEDIATE', 450.00, 40, 'Plastic pry spudger, ribbon cable insertion tool', 30);

-- ============================================================================
-- 6. TELEVISION (LED / OLED / SMART) - SAC 998717
-- ============================================================================
INSERT INTO service_rate_cards (category, service_code, service_name, labor_tier, base_labor_inr, estimated_duration_minutes, tools_required, warranty_period_days) VALUES
('TELEVISION', 'TV_BACKLIGHT_LED_ARRAY', 'Full Array LED Backlight Strip Overhaul', 'MAJOR', 1200.00, 90, 'Suction cup panel lifter, optical diffuser table, constant-current LED tester', 30),
('TELEVISION', 'TV_MAINBOARD_SMPS_REPAIR', 'Main Motherboard / SMPS Power Supply Board Repair', 'MAJOR', 1100.00, 75, 'Hot air SMD rework station, digital logic probe, regulated bench DC supply', 30),
('TELEVISION', 'TV_TCON_COF_BONDING', 'T-Con Timing Controller Board & LVDS Cable Service', 'INTERMEDIATE', 750.00, 50, 'Anti-static wrist strap, contact cleaner spray, magnifying loupe', 30),
('TELEVISION', 'TV_WALL_MOUNT_INSTALL', 'Heavy Duty Articulated Swivel Wall Mount Bracket', 'BASIC', 399.00, 35, 'Impact hammer drill, masonry bits, spirit bubble level, stud finder', 30),
('TELEVISION', 'TV_SPEAKER_REPAIR', 'Internal Acoustic Sound Chamber Speaker Swap', 'BASIC', 350.00, 30, 'Torx driver set, frequency sweep audio test signal generator', 30);

-- Total Rate Card records: 40 granular statutory items across 6 categories
