-- FixConnect - Andhra Pradesh Statutory GST, Commercial Taxes & E-Way Bill Master Tables
-- In accordance with AP Commercial Taxes Department & CBIC GST Circulars
-- Headquartered at Vijayawada, NTR District (State Code: 37)

CREATE TABLE IF NOT EXISTS ap_gst_jurisdictions (
    jurisdiction_code VARCHAR(20) PRIMARY KEY,
    division_name VARCHAR(100) NOT NULL,
    circle_office VARCHAR(100) NOT NULL,
    district_name VARCHAR(50) NOT NULL,
    address TEXT NOT NULL,
    contact_phone VARCHAR(20) NOT NULL,
    state_code VARCHAR(2) DEFAULT '37'
);

INSERT INTO ap_gst_jurisdictions (jurisdiction_code, division_name, circle_office, district_name, address, contact_phone) VALUES
('AP-VJA-DIV-01', 'Vijayawada-1 Commercial Tax Division', 'Governorpet Circle', 'NTR District', 'Commercial Taxes Complex, Bandar Road, Vijayawada - 520002', '0866-2472910'),
('AP-VJA-DIV-02', 'Vijayawada-1 Commercial Tax Division', 'Gandhinagar Circle', 'NTR District', 'Commercial Taxes Complex, Bandar Road, Vijayawada - 520003', '0866-2472911'),
('AP-VJA-DIV-03', 'Vijayawada-1 Commercial Tax Division', 'Bhavanipuram Circle', 'NTR District', 'Commercial Taxes Complex, Bhavanipuram, Vijayawada - 520012', '0866-2472912'),
('AP-VJA-DIV-04', 'Vijayawada-2 Commercial Tax Division', 'Patamata Circle', 'NTR District', 'Commercial Taxes Building, Auto Nagar, Vijayawada - 520007', '0866-2483100'),
('AP-VJA-DIV-05', 'Vijayawada-2 Commercial Tax Division', 'Auto Nagar Circle', 'NTR District', 'Commercial Taxes Building, Auto Nagar, Vijayawada - 520007', '0866-2483101'),
('AP-VJA-DIV-06', 'Vijayawada-2 Commercial Tax Division', 'Benz Circle Special Circle', 'NTR District', 'Commercial Taxes Building, MG Road, Vijayawada - 520010', '0866-2483102'),
('AP-GNT-DIV-01', 'Guntur Commercial Tax Division', 'Guntur Central Circle', 'Guntur District', 'Collectorate Road, Guntur - 522004', '0863-2234190'),
('AP-KRI-DIV-01', 'Machilipatnam Commercial Tax Division', 'Machilipatnam Port Circle', 'Krishna District', 'Court Road, Machilipatnam - 521001', '08672-225100');

-- ============================================================================
-- 2. STATUTORY TAX RATES & TDS APPORTIONMENT SCHEDULE
-- ============================================================================
CREATE TABLE IF NOT EXISTS tax_rate_schedules (
    schedule_id VARCHAR(30) PRIMARY KEY,
    transaction_type VARCHAR(50) NOT NULL,
    sac_or_hsn_code VARCHAR(20) NOT NULL,
    cgst_pct DECIMAL(5, 2) NOT NULL,
    sgst_pct DECIMAL(5, 2) NOT NULL,
    igst_pct DECIMAL(5, 2) NOT NULL,
    tds_194c_individual_pct DECIMAL(5, 2) DEFAULT 1.00,
    tds_194c_company_pct DECIMAL(5, 2) DEFAULT 2.00,
    threshold_for_tds_single_inr DECIMAL(10, 2) DEFAULT 30000.00,
    threshold_for_tds_aggregate_inr DECIMAL(10, 2) DEFAULT 100000.00,
    eway_bill_mandatory_threshold_inr DECIMAL(10, 2) DEFAULT 50000.00,
    description TEXT NOT NULL
);

INSERT INTO tax_rate_schedules (schedule_id, transaction_type, sac_or_hsn_code, cgst_pct, sgst_pct, igst_pct, description) VALUES
('SCH-LABOR-AC', 'SERVICE_LABOR', '998717', 9.00, 9.00, 18.00, 'AC repair, gas charging, and maintenance labor charges'),
('SCH-LABOR-REF', 'SERVICE_LABOR', '998717', 9.00, 9.00, 18.00, 'Refrigerator compressor overhaul and thermostat repair labor'),
('SCH-LABOR-WM', 'SERVICE_LABOR', '998717', 9.00, 9.00, 18.00, 'Washing machine tub bearing press and pump replacement labor'),
('SCH-LABOR-RO', 'SERVICE_LABOR', '998717', 9.00, 9.00, 18.00, 'RO purifier sanitization and booster pump service labor'),
('SCH-LABOR-TV', 'SERVICE_LABOR', '998717', 9.00, 9.00, 18.00, 'Television LED backlight replacement and motherboard micro-soldering labor'),
('SCH-PART-CAPACITOR', 'SPARE_PART', '853225', 9.00, 9.00, 18.00, 'AC Motor run capacitors (35 uF to 60 uF 440V AC)'),
('SCH-PART-GAS-R32', 'REFRIGERANT_GAS', '290339', 9.00, 9.00, 18.00, 'R-32 Difluoromethane refrigerant gas canisters'),
('SCH-PART-GAS-R410A', 'REFRIGERANT_GAS', '382478', 9.00, 9.00, 18.00, 'R-410A Blended refrigerant cylinders'),
('SCH-PART-COMPRESSOR', 'SPARE_PART', '841430', 9.00, 9.00, 18.00, 'Hermetic rotary and inverter compressors'),
('SCH-PART-RO-MEMBRANE', 'SPARE_PART', '842121', 9.00, 9.00, 18.00, 'TFC Polyamide RO dry membrane 75/100 GPD'),
('SCH-PART-COPPER-PIPE', 'SPARE_PART', '741110', 9.00, 9.00, 18.00, 'Seamless copper tube for HVAC refrigerant lines');

-- ============================================================================
-- 3. E-WAY BILL MOVEMENT VEHICLE SPECIFICATIONS (ANDHRA PRADESH)
-- ============================================================================
CREATE TABLE IF NOT EXISTS eway_vehicle_rules (
    vehicle_type_code VARCHAR(20) PRIMARY KEY,
    vehicle_category VARCHAR(50) NOT NULL,
    max_payload_kg DECIMAL(8, 2) NOT NULL,
    speed_governor_limit_kmh DECIMAL(5, 1) NOT NULL,
    validity_per_day_km DECIMAL(6, 1) DEFAULT 200.0,
    interstate_permit_required BOOLEAN DEFAULT FALSE,
    description TEXT NOT NULL
);

INSERT INTO eway_vehicle_rules (vehicle_type_code, vehicle_category, max_payload_kg, speed_governor_limit_kmh, validity_per_day_km, description) VALUES
('VEH-2W', 'Two-Wheeler / Scooter (Two-Wheeler Service Van)', 50.00, 50.0, 100.0, 'Technician two-wheeler carrying portable toolkits and light spares (capacitors, relays, thermostats)'),
('VEH-3W-CARGO', 'Three-Wheeler Cargo Auto (Ape / Piaggio / Bajaj Maxima)', 500.00, 45.0, 150.0, 'Urban shuttle carrying compressors, washing machine drums, and gas cylinders between city warehouses'),
('VEH-LCV-VAN', 'Light Commercial Vehicle (Tata Ace / Mahindra Bolero Maxi Truck)', 1250.00, 60.0, 200.0, 'Regional logistics vehicle transferring palletized inventory from Auto Nagar Central Hub to Guntur and Machilipatnam');

-- Total statutory tax & jurisdiction records: 22 comprehensive records
