-- FixConnect - Statutory GST SAC & HSN Master Classification Table
-- In accordance with Central Board of Indirect Taxes and Customs (CBIC) & Andhra Pradesh State GST (SGST) Rules
-- Includes SAC 998717 Maintenance & Repair Services, Chapter 84/85 Spare Parts HSN Codes, and Section 194C TDS Rates.

CREATE TABLE IF NOT EXISTS gst_statutory_master (
    code_id VARCHAR(20) PRIMARY KEY,
    code_type VARCHAR(10) NOT NULL, -- 'SAC' for services, 'HSN' for physical spare parts
    tariff_heading VARCHAR(10) NOT NULL,
    description TEXT NOT NULL,
    cgst_rate DECIMAL(5, 2) DEFAULT 9.00,
    sgst_rate DECIMAL(5, 2) DEFAULT 9.00,
    igst_rate DECIMAL(5, 2) DEFAULT 18.00,
    tds_194c_individual_rate DECIMAL(5, 2) DEFAULT 1.00,
    tds_194c_corporate_rate DECIMAL(5, 2) DEFAULT 2.00,
    unit_of_measurement VARCHAR(20) DEFAULT 'NOS',
    reverse_charge_applicable BOOLEAN DEFAULT FALSE,
    effective_from DATE DEFAULT '2026-04-01'
);

-- ============================================================================
-- 1. SAC CODES (SERVICES ACCOUNTING CODE) - REPAIR & MAINTENANCE
-- ============================================================================
INSERT INTO gst_statutory_master (code_id, code_type, tariff_heading, description, cgst_rate, sgst_rate, igst_rate, unit_of_measurement) VALUES
('SAC-998717-01', 'SAC', '998717', 'Maintenance and repair services of domestic air conditioners (split, window, inverter)', 9.00, 9.00, 18.00, 'HOURS'),
('SAC-998717-02', 'SAC', '998717', 'Maintenance and repair services of commercial and domestic refrigeration equipment', 9.00, 9.00, 18.00, 'HOURS'),
('SAC-998717-03', 'SAC', '998717', 'Maintenance and repair services of automatic washing machines and dryers', 9.00, 9.00, 18.00, 'HOURS'),
('SAC-998717-04', 'SAC', '998717', 'Maintenance, filter overhaul and sanitization of Reverse Osmosis (RO) purifiers', 9.00, 9.00, 18.00, 'HOURS'),
('SAC-998717-05', 'SAC', '998717', 'Maintenance and electronic circuitry repair of microwave ovens and induction cooktops', 9.00, 9.00, 18.00, 'HOURS'),
('SAC-998717-06', 'SAC', '998717', 'Maintenance, display panel service, and motherboard micro-soldering of LED/Smart TVs', 9.00, 9.00, 18.00, 'HOURS'),
('SAC-998719-01', 'SAC', '998719', 'Installation and uninstallation services of split air conditioning equipment', 9.00, 9.00, 18.00, 'JOBS'),
('SAC-998719-02', 'SAC', '998719', 'Plumbing line connection and electrical point wiring for washing machines and RO units', 9.00, 9.00, 18.00, 'JOBS');

-- ============================================================================
-- 2. HSN CODES (HARMONIZED SYSTEM OF NOMENCLATURE) - REFRIGERANTS & GASES
-- ============================================================================
INSERT INTO gst_statutory_master (code_id, code_type, tariff_heading, description, cgst_rate, sgst_rate, igst_rate, unit_of_measurement) VALUES
('HSN-290339-R32', 'HSN', '290339', 'Difluoromethane (Refrigerant Gas R-32, Zero ODP, Low GWP, Flammable Grade 2L)', 9.00, 9.00, 18.00, 'KGS'),
('HSN-382478-R410A', 'HSN', '382478', 'Mixture containing difluoromethane and pentafluoroethane (Refrigerant R-410A Blended)', 9.00, 9.00, 18.00, 'KGS'),
('HSN-290339-R134a', 'HSN', '290339', '1,1,1,2-Tetrafluoroethane (Refrigerant Gas R-134a for Domestic Fridges & Auto AC)', 9.00, 9.00, 18.00, 'KGS'),
('HSN-290110-R600a', 'HSN', '290110', 'Isobutane hydrocarbon refrigerant gas (R-600a for Frost-Free Inverter Refrigerators)', 9.00, 9.00, 18.00, 'KGS'),
('HSN-280430-N2', 'HSN', '280430', 'Compressed dry nitrogen gas for high pressure HVAC piping leak detection (350 PSI)', 9.00, 9.00, 18.00, 'CUM');

-- ============================================================================
-- 3. HSN CODES - COMPRESSORS & ROTATING MOTORS (CHAPTER 84)
-- ============================================================================
INSERT INTO gst_statutory_master (code_id, code_type, tariff_heading, description, cgst_rate, sgst_rate, igst_rate, unit_of_measurement) VALUES
('HSN-841430-01', 'HSN', '841430', 'Hermetic rotary and twin-rotary inverter compressors for air conditioning (1.0 to 2.0 Ton)', 9.00, 9.00, 18.00, 'NOS'),
('HSN-841430-02', 'HSN', '841430', 'Hermetic reciprocating inverter compressors for domestic refrigerators (1/4 HP to 1/6 HP)', 9.00, 9.00, 18.00, 'NOS'),
('HSN-850110-01', 'HSN', '850110', 'Permanent split capacitor (PSC) / Brushless DC (BLDC) indoor cross-flow blower motor', 9.00, 9.00, 18.00, 'NOS'),
('HSN-850110-02', 'HSN', '850110', 'Outdoor condenser fan axial motor with weather-resistant sealed bearings', 9.00, 9.00, 18.00, 'NOS'),
('HSN-841370-01', 'HSN', '841370', 'Centrifugal electric drain discharge pump for front and top load washing machines', 9.00, 9.00, 18.00, 'NOS'),
('HSN-841381-01', 'HSN', '841381', 'Diaphragm booster pump 24V/36V DC, 100 GPD for domestic RO water filtration systems', 9.00, 9.00, 18.00, 'NOS'),
('HSN-850140-01', 'HSN', '850140', 'Universal series wound motor & direct drive inverter motor for washing machines', 9.00, 9.00, 18.00, 'NOS'),
('HSN-850110-03', 'HSN', '850110', 'Synchronous turntable rotating gear motor for microwave ovens (4W 220V AC 5/6 RPM)', 9.00, 9.00, 18.00, 'NOS');

-- ============================================================================
-- 4. HSN CODES - ELECTRONIC BOARDS, SENSORS & VALVES (CHAPTER 84 & 85)
-- ============================================================================
INSERT INTO gst_statutory_master (code_id, code_type, tariff_heading, description, cgst_rate, sgst_rate, igst_rate, unit_of_measurement) VALUES
('HSN-853400-01', 'HSN', '853400', 'Printed circuit assemblies, inverter outdoor IPM drive controller power boards', 9.00, 9.00, 18.00, 'NOS'),
('HSN-853400-02', 'HSN', '853400', 'Smart TV motherboard logic printed circuit assemblies with integrated system-on-chip', 9.00, 9.00, 18.00, 'NOS'),
('HSN-853225-01', 'HSN', '853225', 'Dielectric AC motor run capacitors (Metallized polypropylene, 35 uF, 45 uF, 50 uF 440V)', 9.00, 9.00, 18.00, 'NOS'),
('HSN-848180-01', 'HSN', '848180', 'Electromagnetic 2-way and 3-way solenoid water inlet valves for washing machines', 9.00, 9.00, 18.00, 'NOS'),
('HSN-848180-02', 'HSN', '848180', 'Automatic shut-off solenoid valve (SV) 24V DC for RO water purifiers', 9.00, 9.00, 18.00, 'NOS'),
('HSN-903210-01', 'HSN', '903210', 'Bimetallic defrost thermostats and NTC 10k thermistor temperature sensors', 9.00, 9.00, 18.00, 'NOS'),
('HSN-854071-01', 'HSN', '854071', 'Continuous wave magnetron vacuum tube microwave oscillator (2450 MHz 900W)', 9.00, 9.00, 18.00, 'NOS'),
('HSN-852990-01', 'HSN', '852990', 'High-luminance LED backlight strip arrays with optical diffusers for LED televisions', 9.00, 9.00, 18.00, 'SETS');

-- ============================================================================
-- 5. HSN CODES - FILTERS, COPPER PIPES & MECHANICAL COMPONENTS
-- ============================================================================
INSERT INTO gst_statutory_master (code_id, code_type, tariff_heading, description, cgst_rate, sgst_rate, igst_rate, unit_of_measurement) VALUES
('HSN-842121-01', 'HSN', '842121', 'Thin-film composite (TFC) polyamide Reverse Osmosis (RO) dry membranes (75/100 GPD)', 9.00, 9.00, 18.00, 'NOS'),
('HSN-842121-02', 'HSN', '842121', 'Spun polypropylene 5-micron sediment pre-filter cartridge (10-inch standard)', 9.00, 9.00, 18.00, 'NOS'),
('HSN-842121-03', 'HSN', '842121', 'Extruded activated carbon block bacteriostatic filter cartridge (10-inch)', 9.00, 9.00, 18.00, 'NOS'),
('HSN-741110-01', 'HSN', '741110', 'Deoxidized High Phosphorus (DHP) copper tubing for HVAC suction & liquid lines', 9.00, 9.00, 18.00, 'MTRS'),
('HSN-848210-01', 'HSN', '848210', 'Deep groove chrome steel sealed ball bearings (6204-2RS, 6205-2RS, 6206-2RS for washing tubs)', 9.00, 9.00, 18.00, 'NOS'),
('HSN-848410-01', 'HSN', '848410', 'Double-lip radial rotary shaft water seals with stainless steel garter spring', 9.00, 9.00, 18.00, 'NOS');

-- Total statutory master items: 35 tax items spanning SAC 998717, Chapter 84, 85, 29, and 74
