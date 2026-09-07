-- ============================================================================
-- FixConnect - Vijayawada Civic & Emergency Infrastructure Geodatabase
-- ============================================================================
-- Mapping of APCPDCL 33/11kV substations, 11kV distribution feeders,
-- VMC water pumping stations, fire department stations, and emergency corridors.

CREATE TABLE IF NOT EXISTS civic_substations (
    substation_id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    division VARCHAR(100) NOT NULL,
    latitude DECIMAL(10, 6) NOT NULL,
    longitude DECIMAL(10, 6) NOT NULL,
    installed_capacity_mva DECIMAL(6, 2) NOT NULL,
    incomer_kv DECIMAL(4, 1) NOT NULL,
    primary_feeder_count INT NOT NULL,
    commissioned_year INT,
    status VARCHAR(30) DEFAULT 'ACTIVE'
);

CREATE TABLE IF NOT EXISTS civic_distribution_feeders (
    feeder_id VARCHAR(60) PRIMARY KEY,
    substation_id VARCHAR(50) NOT NULL,
    feeder_name VARCHAR(150) NOT NULL,
    feeder_voltage_kv DECIMAL(4, 1) DEFAULT 11.0,
    peak_load_amperes DECIMAL(6, 2) NOT NULL,
    conductor_type VARCHAR(50) DEFAULT 'ACSR_DOG',
    circuit_length_km DECIMAL(6, 2) NOT NULL,
    primary_ward_id INT NOT NULL,
    connected_transformers_count INT NOT NULL,
    FOREIGN KEY (substation_id) REFERENCES civic_substations(substation_id)
);

CREATE TABLE IF NOT EXISTS civic_emergency_stations (
    station_id VARCHAR(50) PRIMARY KEY,
    category VARCHAR(50) NOT NULL, -- 'FIRE_STATION', 'HOSPITAL_TRAUMA', 'POLICE_CONTROL'
    name VARCHAR(150) NOT NULL,
    locality VARCHAR(100) NOT NULL,
    latitude DECIMAL(10, 6) NOT NULL,
    longitude DECIMAL(10, 6) NOT NULL,
    emergency_contact VARCHAR(20) NOT NULL,
    ward_id INT NOT NULL
);

-- ----------------------------------------------------------------------------
-- Substation Master Seed (APCPDCL Vijayawada Circle)
-- ----------------------------------------------------------------------------
INSERT INTO civic_substations VALUES 
('SS-VJA-01', 'Gunadala 132/33/11kV Grid Substation', 'Vijayawada North', 16.516200, 80.662500, 50.00, 132.0, 12, 1982, 'ACTIVE'),
('SS-VJA-02', 'Bhavanipuram 33/11kV Substation', 'Vijayawada West', 16.528400, 80.601900, 20.00, 33.0, 6, 1994, 'ACTIVE'),
('SS-VJA-03', 'Auto Nagar Industrial 33/11kV Substation', 'Vijayawada East', 16.495000, 80.680000, 25.00, 33.0, 8, 1988, 'ACTIVE'),
('SS-VJA-04', 'Governorpet Town 33/11kV Substation', 'Vijayawada Central', 16.512500, 80.627800, 16.00, 33.0, 6, 1976, 'ACTIVE'),
('SS-VJA-05', 'Benz Circle Commercial 33/11kV Substation', 'Vijayawada Central', 16.498800, 80.651400, 20.00, 33.0, 7, 2002, 'ACTIVE'),
('SS-VJA-06', 'One Town Heritage 33/11kV Substation', 'Vijayawada West', 16.518100, 80.612200, 12.50, 33.0, 5, 1970, 'ACTIVE'),
('SS-VJA-07', 'Patamata High School Road 33/11kV Substation', 'Vijayawada East', 16.492100, 80.661200, 16.00, 33.0, 6, 2005, 'ACTIVE'),
('SS-VJA-08', 'Kanuru APCPDCL 33/11kV Substation', 'Vijayawada East', 16.485500, 80.692300, 16.00, 33.0, 5, 2011, 'ACTIVE'),
('SS-VJA-09', 'Ajit Singh Nagar 33/11kV Substation', 'Vijayawada North', 16.538000, 80.638500, 20.00, 33.0, 7, 1998, 'ACTIVE'),
('SS-VJA-10', 'Moghalrajpuram Hill Road 33/11kV Substation', 'Vijayawada Central', 16.504200, 80.639100, 12.50, 33.0, 5, 1990, 'ACTIVE'),
('SS-VJA-11', 'Satyanarayanapuram 33/11kV Substation', 'Vijayawada Central', 16.521000, 80.632000, 16.00, 33.0, 6, 1985, 'ACTIVE'),
('SS-VJA-12', 'Gannavaram Airport Road 33/11kV Substation', 'Vijayawada Rural', 16.541200, 80.796500, 25.00, 33.0, 8, 2014, 'ACTIVE'),
('SS-VJA-13', 'Enikepadu Industrial 33/11kV Substation', 'Vijayawada East', 16.518800, 80.712000, 20.00, 33.0, 6, 2012, 'ACTIVE'),
('SS-VJA-14', 'Ibrahimpatnam Thermal 33/11kV Substation', 'Vijayawada West', 16.589000, 80.521000, 31.50, 33.0, 9, 1979, 'ACTIVE'),
('SS-VJA-15', 'Tadepalli Bypass 33/11kV Substation', 'Vijayawada South', 16.482000, 80.605000, 20.00, 33.0, 6, 2016, 'ACTIVE');

-- ----------------------------------------------------------------------------
-- 11kV Distribution Feeder Network
-- ----------------------------------------------------------------------------
INSERT INTO civic_distribution_feeders VALUES
('FDR-0101', 'SS-VJA-01', 'Mary Matha Shrine Express 11kV', 11.0, 142.5, 'ACSR_DOG', 4.20, 14, 28),
('FDR-0102', 'SS-VJA-01', 'Gunadala Ring Road Commercial 11kV', 11.0, 195.0, 'ACSR_DOG', 6.80, 15, 42),
('FDR-0103', 'SS-VJA-01', 'Ramavarappadu Junction Feeder 11kV', 11.0, 160.2, 'ACSR_DOG', 5.10, 16, 35),
('FDR-0201', 'SS-VJA-02', 'Riverview Colony Feeder 11kV', 11.0, 110.0, 'ACSR_WOLF', 3.40, 29, 22),
('FDR-0202', 'SS-VJA-02', 'Swathi Road Commercial 11kV', 11.0, 175.5, 'ACSR_DOG', 5.60, 30, 38),
('FDR-0203', 'SS-VJA-02', 'Kummaripalem Market 11kV', 11.0, 185.0, 'ACSR_DOG', 4.80, 31, 40),
('FDR-0301', 'SS-VJA-03', 'Auto Nagar Industrial Gate 1 Feeder', 11.0, 280.0, 'ACSR_PANTHER', 7.50, 10, 55),
('FDR-0302', 'SS-VJA-03', 'Kanuru Cross Commercial Feeder 11kV', 11.0, 210.0, 'ACSR_DOG', 6.20, 11, 44),
('FDR-0303', 'SS-VJA-03', 'Central Transport Depot 11kV', 11.0, 165.0, 'ACSR_DOG', 4.90, 12, 32),
('FDR-0401', 'SS-VJA-04', 'Eluru Road Textile Market 11kV', 11.0, 240.0, 'ACSR_PANTHER', 4.10, 22, 48),
('FDR-0402', 'SS-VJA-04', 'MGM Medical Complex Express 11kV', 11.0, 190.0, 'ACSR_DOG', 3.20, 23, 30),
('FDR-0403', 'SS-VJA-04', 'Besant Park Residential 11kV', 11.0, 135.0, 'ACSR_DOG', 3.80, 24, 26),
('FDR-0501', 'SS-VJA-05', 'M.G. Road Commercial Express 11kV', 11.0, 290.0, 'ACSR_PANTHER', 5.40, 7, 52),
('FDR-0502', 'SS-VJA-05', 'Patamata Main Road 11kV', 11.0, 215.0, 'ACSR_DOG', 4.70, 8, 41),
('FDR-0503', 'SS-VJA-05', 'Pinnamaneni Hospital Feeder 11kV', 11.0, 170.0, 'ACSR_DOG', 3.60, 9, 29),
('FDR-0601', 'SS-VJA-06', 'Sri Durga Temple Ghat Road 11kV', 11.0, 155.0, 'ACSR_DOG', 3.90, 26, 31),
('FDR-0602', 'SS-VJA-06', 'Kaleswara Rao Market 11kV', 11.0, 225.0, 'ACSR_DOG', 4.40, 27, 45),
('FDR-0603', 'SS-VJA-06', 'Brahmana Street Heritage 11kV', 11.0, 140.0, 'ACSR_DOG', 2.90, 28, 28);

-- ----------------------------------------------------------------------------
-- Emergency Infrastructure Directory
-- ----------------------------------------------------------------------------
INSERT INTO civic_emergency_stations VALUES
('EMG-FS-01', 'FIRE_STATION', 'Vijayawada Main Fire Station (Old Bus Stand)', 'Governorpet', 16.511000, 80.626000, '0866-2571101', 22),
('EMG-FS-02', 'FIRE_STATION', 'Auto Nagar Industrial Fire Station', 'Auto Nagar', 16.494000, 80.678000, '0866-2542101', 10),
('EMG-FS-03', 'FIRE_STATION', 'Ajit Singh Nagar North Fire Station', 'Singh Nagar', 16.536000, 80.635000, '0866-2533101', 18),
('EMG-FS-04', 'FIRE_STATION', 'Bhavanipuram West Fire Station', 'Bhavanipuram', 16.526000, 80.603000, '0866-2411101', 29),
('EMG-HOSP-01', 'HOSPITAL_TRAUMA', 'Government General Hospital (Old GGH)', 'Hanumanpet', 16.514000, 80.624000, '0866-2576100', 23),
('EMG-HOSP-02', 'HOSPITAL_TRAUMA', 'New Government General Hospital (New GGH)', 'Gunadala', 16.518000, 80.665000, '0866-2450100', 14),
('EMG-HOSP-03', 'HOSPITAL_TRAUMA', 'Andhra Hospital Heart & Brain Institute', 'Governorpet', 16.509000, 80.629000, '0866-2574757', 24),
('EMG-HOSP-04', 'HOSPITAL_TRAUMA', 'Ayush Hospital Emergency & Trauma', 'Ramavarappadu Ring Road', 16.521000, 80.669000, '0866-6677777', 16),
('EMG-POL-01', 'POLICE_CONTROL', 'Vijayawada Police Commissionerate Command Control', 'MG Road', 16.503000, 80.642000, '100 / 0866-2490600', 8),
('EMG-POL-02', 'POLICE_CONTROL', 'Governorpet Police Station', 'Governorpet', 16.512000, 80.627000, '0866-2571233', 22),
('EMG-POL-03', 'POLICE_CONTROL', 'Patamata Police Station', 'Patamata', 16.495000, 80.655000, '0866-2471333', 8),
('EMG-POL-04', 'POLICE_CONTROL', 'Bhavanipuram Police Station', 'Bhavanipuram', 16.529000, 80.600500, '0866-2411233', 30);
