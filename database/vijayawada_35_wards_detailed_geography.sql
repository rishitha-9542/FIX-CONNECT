-- FixConnect - Vijayawada Municipal Corporation (VMC) 35-Ward Detailed Geographic Master
-- Comprehensive geographic landmarks, coordinates, canal crossings, and transit speed profiles
-- NTR District, Andhra Pradesh, India

CREATE TABLE IF NOT EXISTS vmc_ward_geography (
    ward_id VARCHAR(20) PRIMARY KEY,
    ward_number INTEGER NOT NULL,
    ward_name VARCHAR(100) NOT NULL,
    zone_name VARCHAR(50) NOT NULL,
    circle_office VARCHAR(100) NOT NULL,
    latitude DECIMAL(9, 6) NOT NULL,
    longitude DECIMAL(9, 6) NOT NULL,
    pincode VARCHAR(6) NOT NULL,
    prominent_landmarks TEXT NOT NULL,
    canal_crossing_required BOOLEAN DEFAULT FALSE,
    canal_names TEXT,
    peak_traffic_congestion_index DECIMAL(3, 2) DEFAULT 1.20,
    avg_transit_speed_kmh DECIMAL(4, 1) DEFAULT 25.0,
    monsoon_waterlogging_risk VARCHAR(20) DEFAULT 'LOW'
);

INSERT INTO vmc_ward_geography (ward_id, ward_number, ward_name, zone_name, circle_office, latitude, longitude, pincode, prominent_landmarks, canal_crossing_required, canal_names, peak_traffic_congestion_index, avg_transit_speed_kmh, monsoon_waterlogging_risk) VALUES
('VMC_W01', 1, 'Kothapeta & Brahmin Street', 'Zone-I (Old City)', 'One Town Circle Office', 16.518600, 80.612400, '520001', 'Kanaka Durga Temple Steps, Brahmin Street, Mallikarjuna Temple', FALSE, NULL, 1.45, 18.0, 'HIGH'),
('VMC_W02', 2, 'Chitti Nagar & Kabela', 'Zone-I (Old City)', 'One Town Circle Office', 16.524200, 80.609100, '520001', 'Chitti Nagar Centre, Tunnel Junction, Kabela Slaughterhouse Road', FALSE, NULL, 1.30, 20.0, 'MEDIUM'),
('VMC_W03', 3, 'Panja Centre & Islampet', 'Zone-I (Old City)', 'One Town Circle Office', 16.514800, 80.617900, '520001', 'Historic Panja Centre, Jamia Masjid, Flower Market', FALSE, NULL, 1.50, 15.0, 'MEDIUM'),
('VMC_W04', 4, 'Prakasam Barrage & Seetharampuram', 'Zone-I (Old City)', 'One Town Circle Office', 16.509800, 80.611200, '520001', 'Prakasam Barrage Gate 1, Krishna River Bank, Sitaramaswamy Temple', FALSE, NULL, 1.25, 22.0, 'HIGH'),
('VMC_W05', 5, 'Kaleswara Rao Market & Tarapet', 'Zone-I (Old City)', 'One Town Circle Office', 16.511200, 80.621000, '520001', 'KR Market Commercial Yard, Tarapet Iron Market, Railway Goods Shed', FALSE, NULL, 1.55, 14.0, 'HIGH'),
('VMC_W06', 6, 'Fish Market & Nehru Bazar', 'Zone-I (Old City)', 'One Town Circle Office', 16.516500, 80.624100, '520001', 'Wholesale Fish Market, Nehru Cloth Market, Samarangam Chowk', FALSE, NULL, 1.40, 16.0, 'MEDIUM'),
('VMC_W07', 7, 'Governorpet Commercial Hub', 'Zone-II (Central)', 'Governorpet Circle Office', 16.512400, 80.629800, '520002', 'Prakasam Road, Eluru Road Junction, Rajagopalachari Street, Big Bazaar', TRUE, 'Eluru Canal', 1.60, 15.0, 'LOW'),
('VMC_W08', 8, 'Besant Road & Museum Road', 'Zone-II (Central)', 'Governorpet Circle Office', 16.510500, 80.633400, '520002', 'Besant Road Electronic Market, Victoria Jubilee Museum, Swarna Palace Centre', TRUE, 'Ryves Canal', 1.65, 12.0, 'LOW'),
('VMC_W09', 9, 'Arundalpet & Buckinghampet', 'Zone-II (Central)', 'Governorpet Circle Office', 16.515800, 80.632100, '520002', 'Arundalpet Post Office, Old Government Hospital Road, Pushpa Hotel', TRUE, 'Eluru Canal', 1.35, 20.0, 'LOW'),
('VMC_W10', 10, 'Suryaraopet Residential & Clinics', 'Zone-II (Central)', 'Governorpet Circle Office', 16.508200, 80.638500, '520002', 'Governor Office, Anjaneya Temple, Pioneer Hospital Corridor', TRUE, 'Ryves Canal', 1.30, 22.0, 'LOW'),
('VMC_W11', 11, 'Labbipet Commercial Zone', 'Zone-II (Central)', 'Governorpet Circle Office', 16.503400, 80.642100, '520010', 'MG Road Commercial Complex, Gateway Hotel, Trendset Mall Corridor', TRUE, 'Bandar Canal', 1.55, 18.0, 'LOW'),
('VMC_W12', 12, 'Moghalrajpuram & Caves Corridor', 'Zone-II (Central)', 'Governorpet Circle Office', 16.507100, 80.651200, '520010', 'Historic Moghalrajpuram Rock-cut Caves, Siddhartha Academy, Sub-Jail', FALSE, NULL, 1.25, 24.0, 'LOW'),
('VMC_W13', 13, 'Siddhartha Nagar & Pinnamaneni', 'Zone-III (East)', 'Patamata Circle Office', 16.501200, 80.655800, '520010', 'Siddhartha Medical College, Pinnamaneni Polyclinic Road, Tikkle Road', FALSE, NULL, 1.20, 25.0, 'LOW'),
('VMC_W14', 14, 'Benz Circle Commercial Node', 'Zone-III (East)', 'Patamata Circle Office', 16.498800, 80.659200, '520010', 'Benz Circle Flyover, Jyothi Mall, Novotel Hotel, MG Road Termination', TRUE, 'Bandar Canal', 1.70, 14.0, 'LOW'),
('VMC_W15', 15, 'Patamata High School Road', 'Zone-III (East)', 'Patamata Circle Office', 16.494200, 80.662500, '520010', 'Zilla Parishad High School, Pantakaluva Road, NTR Circle', TRUE, 'Ryves Canal', 1.30, 22.0, 'MEDIUM'),
('VMC_W16', 16, 'Patamata Lanka & Auto Nagar Gate', 'Zone-III (East)', 'Patamata Circle Office', 16.491000, 80.669800, '520010', 'Auto Nagar Entrance Arch, Time Hospital, High Court Judges Colony', FALSE, NULL, 1.35, 22.0, 'LOW'),
('VMC_W17', 17, 'Auto Nagar 100 Feet Industrial Road', 'Zone-III (East)', 'Patamata Circle Office', 16.496500, 80.681200, '520007', '100 Feet Road Industrial Warehouses, APIIC Zonal Office, Heavy Vehicle Hub', FALSE, NULL, 1.40, 20.0, 'LOW'),
('VMC_W18', 18, 'Auto Nagar Industrial Estate Ph-2', 'Zone-III (East)', 'Patamata Circle Office', 16.501500, 80.688500, '520007', 'Spare Parts Distribution Centers, Sheet Metal Works, Diesel Shed Road', FALSE, NULL, 1.25, 24.0, 'LOW'),
('VMC_W19', 19, 'Guru Nanak Colony & Ashok Nagar', 'Zone-III (East)', 'Patamata Circle Office', 16.508500, 80.668200, '520008', 'Guru Nanak Colony Park, Gurudwara Sahib, ITI Road Junction', FALSE, NULL, 1.20, 26.0, 'LOW'),
('VMC_W20', 20, 'RTC Workshop & Krishna Lanka North', 'Zone-IV (South)', 'Krishna Lanka Circle Office', 16.501000, 80.628500, '520013', 'APSRTC Central Workshop, Ranigarithota, Karakatta Road Entry', TRUE, 'Bandar Canal', 1.35, 20.0, 'HIGH'),
('VMC_W21', 21, 'Krishna Lanka Central & Fire Station', 'Zone-IV (South)', 'Krishna Lanka Circle Office', 16.497500, 80.634100, '520013', 'National Highway 16 Bypass, Krishna Lanka Fire Station, Flood Wall Gate 3', FALSE, NULL, 1.40, 22.0, 'HIGH'),
('VMC_W22', 22, 'Taraka Rama Nagar & Karakatta', 'Zone-IV (South)', 'Krishna Lanka Circle Office', 16.492500, 80.639800, '520013', 'Krishna River Bund, Taraka Rama Nagar Community Hall, Padmavathi Ghat', FALSE, NULL, 1.20, 24.0, 'HIGH'),
('VMC_W23', 23, 'Bhavanipuram Housing Board', 'Zone-V (West)', 'Bhavanipuram Circle Office', 16.529800, 80.598500, '520012', 'AP Housing Board Colony, Swathi Theatre Centre, Iron Yard Bypass', FALSE, NULL, 1.25, 25.0, 'LOW'),
('VMC_W24', 24, 'Bhavanipuram Ferry & Punnami Ghat', 'Zone-V (West)', 'Bhavanipuram Circle Office', 16.521500, 80.589500, '520012', 'Punnami Tourism Ghat, Berm Park, Ferry Road, Krishna River Water Intake', FALSE, NULL, 1.15, 28.0, 'MEDIUM'),
('VMC_W25', 25, 'Vidyadharapuram Main Road', 'Zone-V (West)', 'Bhavanipuram Circle Office', 16.534200, 80.602500, '520012', 'RTC Bus Depot 2, Vidyadharapuram Market, Timber Depot', FALSE, NULL, 1.30, 22.0, 'LOW'),
('VMC_W26', 26, 'Kummaripalem & Tunnel Centre', 'Zone-V (West)', 'Bhavanipuram Circle Office', 16.528000, 80.608000, '520012', 'New Tunnel Road, Kummaripalem Centre, Sitara Theatre', FALSE, NULL, 1.45, 18.0, 'MEDIUM'),
('VMC_W27', 27, 'Satyanarayanapuram Railway Track', 'Zone-VI (North)', 'SN Puram Circle Office', 16.524500, 80.632500, '520011', 'Railway Quarters, SN Puram Main Road, Shivaji Park', TRUE, 'Budameru Rivulet', 1.35, 20.0, 'HIGH'),
('VMC_W28', 28, 'Gandhinagar Commercial & Press Road', 'Zone-VI (North)', 'SN Puram Circle Office', 16.519500, 80.628500, '520003', 'Andhra Jyothi Press Road, Alankar Theatre Centre, Subhash Bose Statue', TRUE, 'Eluru Canal', 1.55, 16.0, 'LOW'),
('VMC_W29', 29, 'Madhuranagar & Railway Crossing', 'Zone-VI (North)', 'SN Puram Circle Office', 16.529000, 80.641000, '520011', 'Madhuranagar Railway Level Crossing, Shanti Nagar, BRTS Road Corridor', FALSE, NULL, 1.50, 16.0, 'HIGH'),
('VMC_W30', 30, 'Ajit Singh Nagar & Payakapuram', 'Zone-VII (Far North)', 'Singh Nagar Circle Office', 16.541200, 80.642500, '520015', 'Singh Nagar Flyover, Vambay Colony, Pipula Road Junction', TRUE, 'Budameru Rivulet', 1.40, 20.0, 'HIGH'),
('VMC_W31', 31, 'Kandrika & New Rajarajeswaripet', 'Zone-VII (Far North)', 'Singh Nagar Circle Office', 16.552000, 80.648000, '520015', 'Kandrika Panchayat Road, Municipal Water Reservoir, Rajiv Nagar', FALSE, NULL, 1.20, 26.0, 'HIGH'),
('VMC_W32', 32, 'Gunadala Mary Matha Shrine', 'Zone-VIII (North East)', 'Gunadala Circle Office', 16.518500, 80.665000, '520004', 'Gunadala Hill Shrine, Railway Station Gunadala, Ramavarappadu Ring Road', TRUE, 'Eluru Canal', 1.35, 22.0, 'LOW'),
('VMC_W33', 33, 'Ramavarappadu Ring & Enikepadu', 'Zone-VIII (North East)', 'Gunadala Circle Office', 16.526500, 80.681000, '520004', 'Ramavarappadu Ring Flyover, NH-16 Junction, Prasadampadu Border', FALSE, NULL, 1.45, 24.0, 'LOW'),
('VMC_W34', 34, 'Kanuru & Sanath Nagar', 'Zone-VIII (North East)', 'Patamata Circle Office', 16.488000, 80.692000, '520007', 'VR Siddhartha Engineering College, Kanuru Checkpost, Kamayya Thopu', FALSE, NULL, 1.25, 25.0, 'LOW'),
('VMC_W35', 35, 'Tadigadapa & Poranki Corridor', 'Zone-VIII (North East)', 'Patamata Circle Office', 16.479500, 80.704500, '521137', 'Bandar Road Highway Corridor, Tadigadapa Municipal Centre, Poranki Lake', TRUE, 'Bandar Canal', 1.30, 28.0, 'LOW');

-- Total VMC Wards seeded: 35 full municipal divisions with geographic bounds
