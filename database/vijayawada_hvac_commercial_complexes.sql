-- ============================================================================
-- FixConnect - Vijayawada Commercial Complexes & HVAC Engineering Catalog
-- ============================================================================
-- Commercial HVAC tonnage, airflow design CFM, sensible heat ratios,
-- and chiller/VRF specifications across key commercial districts of Vijayawada.

CREATE TABLE IF NOT EXISTS commercial_hvac_profiles (
    complex_id VARCHAR(50) PRIMARY KEY,
    complex_name VARCHAR(150) NOT NULL,
    locality VARCHAR(100) NOT NULL,
    ward_id INT NOT NULL,
    building_gross_sqft INT NOT NULL,
    installed_hvac_system_type VARCHAR(60) NOT NULL, -- 'WATER_COOLED_CHILLER', 'VRF_HEAT_RECOVERY', 'DUCTED_SPLIT_PACKAGE'
    total_refrigeration_tonnage DECIMAL(7, 2) NOT NULL,
    design_airflow_total_cfm INT NOT NULL,
    sensible_heat_ratio DECIMAL(4, 2) NOT NULL,
    fresh_air_ach DECIMAL(4, 2) NOT NULL,
    air_filter_grade VARCHAR(30) DEFAULT 'MERV_13',
    primary_refrigerant VARCHAR(20) DEFAULT 'R410A',
    service_contract_cadence VARCHAR(30) DEFAULT 'MONTHLY'
);

INSERT INTO commercial_hvac_profiles VALUES
('HVAC-VJA-PVP', 'PVP Square Mall', 'M.G. Road (Bandar Road)', 7, 450000, 'WATER_COOLED_CHILLER', 1250.00, 500000, 0.76, 2.50, 'MERV_13', 'R134a', 'BI_WEEKLY'),
('HVAC-VJA-TREND', 'Trendset Mall & Multiplex', 'Benz Circle Corridor', 8, 380000, 'WATER_COOLED_CHILLER', 980.00, 392000, 0.74, 2.80, 'MERV_13', 'R134a', 'BI_WEEKLY'),
('HVAC-VJA-RIPPLE', 'Ripples Mall & Inox Screen', 'M.G. Road', 7, 180000, 'VRF_HEAT_RECOVERY', 450.00, 180000, 0.78, 2.00, 'MERV_11', 'R410A', 'MONTHLY'),
('HVAC-VJA-CENTRO', 'LEPL Centro Mall', 'M.G. Road', 8, 220000, 'VRF_HEAT_RECOVERY', 550.00, 220000, 0.75, 2.20, 'MERV_13', 'R410A', 'MONTHLY'),
('HVAC-VJA-DADDR', 'D-Address Central Mall', 'Bandar Road Patamata', 8, 160000, 'VRF_HEAT_RECOVERY', 400.00, 160000, 0.77, 2.00, 'MERV_11', 'R410A', 'MONTHLY'),
('HVAC-VJA-MED-GGH', 'New Government General Hospital (New GGH)', 'Gunadala North', 14, 650000, 'WATER_COOLED_CHILLER', 1800.00, 720000, 0.72, 6.00, 'HEPA_H14', 'R134a', 'WEEKLY'),
('HVAC-VJA-MED-ANDH', 'Andhra Hospitals Emergency & Cardiac', 'Governorpet', 24, 120000, 'VRF_HEAT_RECOVERY', 320.00, 128000, 0.70, 5.50, 'HEPA_H14', 'R410A', 'WEEKLY'),
('HVAC-VJA-MED-AYUSH','Ayush Multi-Specialty Hospital', 'Ramavarappadu Ring Road', 15, 140000, 'VRF_HEAT_RECOVERY', 380.00, 152000, 0.71, 5.00, 'HEPA_H14', 'R410A', 'WEEKLY'),
('HVAC-VJA-HOT-GATE', 'Gateway Hotel (Taj MG Road)', 'M.G. Road', 7, 210000, 'WATER_COOLED_CHILLER', 520.00, 208000, 0.78, 2.50, 'MERV_13', 'R134a', 'BI_WEEKLY'),
('HVAC-VJA-HOT-NOVO', 'Novotel Vijayawada Varun', 'Bharathi Nagar Benz Circle', 8, 280000, 'WATER_COOLED_CHILLER', 700.00, 280000, 0.77, 2.50, 'MERV_13', 'R134a', 'BI_WEEKLY'),
('HVAC-VJA-HOT-MINER','Minerva Grand Executive Hotel', 'Old Bus Stand Road', 22, 95000, 'VRF_HEAT_RECOVERY', 240.00, 96000, 0.80, 2.00, 'MERV_11', 'R410A', 'MONTHLY'),
('HVAC-VJA-CORP-APIIC','APIIC IALA Bhavan', 'Auto Nagar Industrial Park', 10, 85000, 'DUCTED_SPLIT_PACKAGE', 210.00, 84000, 0.82, 1.80, 'MERV_8', 'R32', 'MONTHLY'),
('HVAC-VJA-CORP-VMC', 'VMC Municipal Commissionerate Headquarters', 'Governorpet', 22, 110000, 'VRF_HEAT_RECOVERY', 280.00, 112000, 0.79, 2.00, 'MERV_11', 'R410A', 'MONTHLY'),
('HVAC-VJA-AIR-GANN', 'Vijayawada International Airport Terminal', 'Gannavaram', 34, 320000, 'WATER_COOLED_CHILLER', 950.00, 380000, 0.73, 4.00, 'MERV_13', 'R134a', 'WEEKLY');
