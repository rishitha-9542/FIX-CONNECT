-- ============================================================================
-- FixConnect - Vijayawada Water Chemistry, Mineral Hardness & TDS Geodatabase
-- ============================================================================
-- Empirical water quality parameters for all Vijayawada municipal divisions,
-- head water filtration works, Krishna river reservoirs, and deep borewell aquifers.

CREATE TABLE IF NOT EXISTS ward_water_chemistry (
    ward_id INT PRIMARY KEY,
    locality_name VARCHAR(150) NOT NULL,
    administrative_circle VARCHAR(50) NOT NULL,
    water_source_type VARCHAR(50) NOT NULL, -- 'KRISHNA_RIVER_MUNICIPAL', 'BOREWELL_DEEP', 'MIXED'
    avg_tds_ppm DECIMAL(6, 2) NOT NULL,
    ph_level DECIMAL(4, 2) NOT NULL,
    calcium_hardness_mg_l DECIMAL(6, 2) NOT NULL,
    magnesium_hardness_mg_l DECIMAL(6, 2) NOT NULL,
    total_alkalinity_mg_l DECIMAL(6, 2) NOT NULL,
    chlorides_mg_l DECIMAL(6, 2) NOT NULL,
    turbidity_ntu DECIMAL(4, 2) NOT NULL,
    sampling_station VARCHAR(150) NOT NULL
);

INSERT INTO ward_water_chemistry VALUES
(1, 'Tarapet Commercial Hub', 'One Town West', 'KRISHNA_RIVER_MUNICIPAL', 185.00, 7.20, 80.00, 28.00, 105.00, 45.00, 1.20, 'Bhavani Ghat Water Works'),
(2, 'Kaleswara Rao Market', 'One Town West', 'KRISHNA_RIVER_MUNICIPAL', 190.00, 7.25, 82.00, 29.00, 108.00, 48.00, 1.30, 'Head Water Works One Town'),
(3, 'Brahmana Street Heritage', 'One Town West', 'KRISHNA_RIVER_MUNICIPAL', 180.00, 7.15, 78.00, 27.00, 102.00, 42.00, 1.10, 'Mallikarjuna Pet Filtration'),
(4, 'Chittinagar Tunnel Road', 'One Town North', 'MIXED', 290.00, 7.50, 125.00, 45.00, 140.00, 72.00, 2.10, 'Chittinagar Elevated Reservoir'),
(5, 'Kabela Meat Market Area', 'One Town North', 'BOREWELL_DEEP', 480.00, 7.90, 195.00, 70.00, 210.00, 125.00, 3.20, 'Kabela Deep Aquifer Pump'),
(6, 'Vidyadharapuram Depot', 'Vijayawada West', 'MIXED', 310.00, 7.55, 130.00, 48.00, 150.00, 80.00, 2.00, 'Vidyadharapuram Over Head Tank'),
(7, 'M.G. Road Central Axis', 'Governorpet Central', 'KRISHNA_RIVER_MUNICIPAL', 195.00, 7.30, 85.00, 30.00, 110.00, 50.00, 1.20, 'Governorpet Filter House'),
(8, 'Patamata Commercial Core', 'Patamata East', 'MIXED', 420.00, 7.80, 180.00, 65.00, 195.00, 110.00, 2.40, 'Patamata High School Reservoir'),
(9, 'Pinnamaneni Polyclinic Road', 'Patamata Central', 'MIXED', 390.00, 7.70, 165.00, 60.00, 180.00, 98.00, 2.20, 'Polyclinic OHT Pumping Station'),
(10, 'Auto Nagar Industrial Zone', 'Auto Nagar East', 'BOREWELL_DEEP', 680.00, 8.10, 260.00, 95.00, 240.00, 185.00, 4.50, 'Auto Nagar Industrial Sump 4'),
(11, 'Kanuru Cross Extension', 'Auto Nagar East', 'BOREWELL_DEEP', 620.00, 8.00, 240.00, 88.00, 230.00, 165.00, 3.80, 'Kanuru APIIC Borewell Station'),
(12, 'Pantakaluva Road Green Corridor', 'Patamata South', 'MIXED', 360.00, 7.60, 150.00, 52.00, 170.00, 88.00, 2.00, 'Pantakaluva Distribution Plant'),
(13, 'Bandar Locks Canal Bank', 'Governorpet South', 'KRISHNA_RIVER_MUNICIPAL', 190.00, 7.25, 84.00, 30.00, 112.00, 48.00, 1.25, 'Bandar Canal Intake Station'),
(14, 'Gunadala Shrine North', 'Gunadala North', 'KRISHNA_RIVER_MUNICIPAL', 210.00, 7.40, 95.00, 35.00, 120.00, 55.00, 1.40, 'Gunadala Hill Sump House'),
(15, 'Ramavarappadu Ring Road', 'Gunadala East', 'MIXED', 350.00, 7.65, 148.00, 54.00, 165.00, 86.00, 2.10, 'Ramavarappadu Elevated Tower'),
(16, 'Prasadampadu Urban Fringe', 'Vijayawada Rural', 'BOREWELL_DEEP', 540.00, 7.95, 215.00, 78.00, 225.00, 142.00, 3.40, 'Prasadampadu Gram Sump'),
(17, 'Enikepadu Industrial Belt', 'Vijayawada Rural', 'BOREWELL_DEEP', 590.00, 8.05, 235.00, 85.00, 235.00, 158.00, 3.60, 'Enikepadu Submersible Station'),
(18, 'Ajit Singh Nagar Central', 'Singh Nagar North', 'MIXED', 330.00, 7.55, 140.00, 50.00, 155.00, 82.00, 2.20, 'Singh Nagar Over Head Tank'),
(19, 'Kandrika Urban Slum Boundary', 'Singh Nagar North', 'BOREWELL_DEEP', 490.00, 7.85, 205.00, 72.00, 215.00, 130.00, 3.50, 'Kandrika Community Borewell'),
(20, 'Pipula Road Industrial Edge', 'Singh Nagar North', 'BOREWELL_DEEP', 520.00, 7.90, 210.00, 76.00, 220.00, 138.00, 3.40, 'Pipula Road Tank Works'),
(21, 'Payakapuram Housing Board', 'Singh Nagar North', 'MIXED', 370.00, 7.70, 155.00, 56.00, 175.00, 92.00, 2.30, 'APHB Colony Sump Payakapuram'),
(22, 'Governorpet Textile Market', 'Governorpet Central', 'KRISHNA_RIVER_MUNICIPAL', 190.00, 7.30, 85.00, 30.00, 110.00, 48.00, 1.20, 'Governorpet Water Works Sump'),
(23, 'Hanumanpet GGH Area', 'Governorpet Central', 'KRISHNA_RIVER_MUNICIPAL', 192.00, 7.30, 86.00, 31.00, 112.00, 49.00, 1.20, 'Old GGH Dedicated Line'),
(24, 'Arundalpet Residential Area', 'Governorpet Central', 'KRISHNA_RIVER_MUNICIPAL', 198.00, 7.35, 88.00, 32.00, 115.00, 51.00, 1.30, 'Arundalpet Water Works Sump'),
(25, 'Suryaraopet Residential', 'Governorpet Central', 'KRISHNA_RIVER_MUNICIPAL', 200.00, 7.35, 90.00, 33.00, 118.00, 52.00, 1.30, 'Suryaraopet Elevated Sump'),
(26, 'One Town Durga Temple Ghat', 'One Town West', 'KRISHNA_RIVER_MUNICIPAL', 185.00, 7.20, 80.00, 28.00, 105.00, 45.00, 1.20, 'Krishna River Pumping Works'),
(27, 'Mallikarjunapet Heritage', 'One Town West', 'KRISHNA_RIVER_MUNICIPAL', 182.00, 7.20, 79.00, 27.00, 104.00, 44.00, 1.15, 'Mallikarjunapet Sump'),
(28, 'Islampet Old Quarter', 'One Town West', 'KRISHNA_RIVER_MUNICIPAL', 188.00, 7.25, 82.00, 29.00, 107.00, 47.00, 1.25, 'Islampet Water Head Reservoir'),
(29, 'Bhavanipuram Swathi Center', 'Vijayawada West', 'MIXED', 340.00, 7.60, 145.00, 50.00, 160.00, 85.00, 2.10, 'Bhavanipuram Main Reservoir'),
(30, 'Kummaripalem Center', 'Vijayawada West', 'MIXED', 320.00, 7.55, 138.00, 48.00, 155.00, 80.00, 2.00, 'Kummaripalem Water Works'),
(31, 'Gollapudi Tollgate Corridor', 'Vijayawada West', 'BOREWELL_DEEP', 460.00, 7.85, 190.00, 68.00, 205.00, 120.00, 3.10, 'Gollapudi Bypass Sump'),
(32, 'Jupudi Industrial Fringe', 'Vijayawada West', 'BOREWELL_DEEP', 580.00, 8.00, 230.00, 84.00, 230.00, 155.00, 3.70, 'Jupudi Submersible Tank'),
(33, 'Kabela Hillock Ridge', 'One Town North', 'BOREWELL_DEEP', 495.00, 7.90, 200.00, 72.00, 212.00, 128.00, 3.30, 'Kabela Ridge Gravity Tank'),
(34, 'Gannavaram Airport Road', 'Vijayawada Rural', 'BOREWELL_DEEP', 430.00, 7.75, 175.00, 62.00, 190.00, 112.00, 2.80, 'Airport Water Treatment Sump'),
(35, 'Tadepalli Krishna South', 'Vijayawada South', 'KRISHNA_RIVER_MUNICIPAL', 215.00, 7.40, 96.00, 36.00, 122.00, 58.00, 1.40, 'Tadepalli Barrage Sump');
