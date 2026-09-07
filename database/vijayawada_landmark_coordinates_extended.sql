-- FixConnect - Vijayawada Landmark Coordinates & Street Navigation Points Master
-- Comprehensive geographic landmarks across all 35 VMC wards (NTR District, Andhra Pradesh)
-- Provides field technicians with precise dispatch reference points, apartments, and commercial complexes.

CREATE TABLE IF NOT EXISTS vmc_landmark_navigation (
    landmark_id VARCHAR(30) PRIMARY KEY,
    ward_id VARCHAR(20) NOT NULL,
    landmark_name VARCHAR(150) NOT NULL,
    landmark_category VARCHAR(50) NOT NULL, -- APARTMENT_COMMUNITY, COMMERCIAL_COMPLEX, HOSPITAL, RELIGIOUS, GOVERNMENT
    street_address TEXT NOT NULL,
    latitude DECIMAL(9, 6) NOT NULL,
    longitude DECIMAL(9, 6) NOT NULL,
    nearest_transit_node VARCHAR(30) NOT NULL,
    technician_parking_available BOOLEAN DEFAULT TRUE,
    entry_gate_instructions TEXT
);

INSERT INTO vmc_landmark_navigation (landmark_id, ward_id, landmark_name, landmark_category, street_address, latitude, longitude, nearest_transit_node, entry_gate_instructions) VALUES
('LM_001', 'VMC_W01', 'Sri Mallikarjuna Swamy Temple', 'RELIGIOUS', 'Brahmin Street, Kothapeta', 16.518200, 80.612800, 'NODE_W01_A', 'Park two-wheeler at temple chariot shed'),
('LM_002', 'VMC_W01', 'Sri Durga Towers Residential', 'APARTMENT_COMMUNITY', 'Main Road, Kothapeta', 16.517500, 80.613500, 'NODE_W01_B', 'Security intercom required at Gate 1'),
('LM_003', 'VMC_W02', 'Chitti Nagar Municipal High School', 'GOVERNMENT', 'School Road, Chitti Nagar', 16.524800, 80.609500, 'NODE_W02_A', 'Two-wheeler access via southern entrance'),
('LM_004', 'VMC_W02', 'Kabela Meat Market Complex', 'COMMERCIAL_COMPLEX', 'Kabela Road, One Town', 16.528000, 80.605800, 'NODE_W02_B', 'Use rear parking bay near weighing scale'),
('LM_005', 'VMC_W03', 'Jamia Masjid Historic Islampet', 'RELIGIOUS', 'Masjid Street, Islampet', 16.517000, 80.619000, 'NODE_W03_B', 'Narrow lane; approach on foot or two-wheeler'),
('LM_006', 'VMC_W03', 'Panja Centre Commercial Yard', 'COMMERCIAL_COMPLEX', 'Panja Centre, One Town', 16.515200, 80.618200, 'NODE_W03_A', 'High congestion zone; avoid peak hours 17:00-20:00'),
('LM_007', 'VMC_W04', 'Prakasam Barrage Inspection Bungalow', 'GOVERNMENT', 'Irrigation Circle, River Bank', 16.509200, 80.611800, 'NODE_W04_A', 'Show FixConnect digital ID card to guard'),
('LM_008', 'VMC_W04', 'Seetharampuram Krishna Enclave', 'APARTMENT_COMMUNITY', 'Seetharampuram Ghat Road', 16.506800, 80.614000, 'NODE_W04_B', 'Visitor parking slot near clubhouse'),
('LM_009', 'VMC_W05', 'Tarapet Wholesale Hardware Guild', 'COMMERCIAL_COMPLEX', 'Iron Yard Road, Tarapet', 16.509000, 80.623000, 'NODE_W05_B', 'Loading dock entrance for spare parts delivery'),
('LM_010', 'VMC_W05', 'Kaleswara Rao Market Vegetable Yard', 'COMMERCIAL_COMPLEX', 'KR Market Main Road', 16.511500, 80.621500, 'NODE_W05_A', 'Heavy pedestrian traffic; park at municipal lot'),
('LM_011', 'VMC_W06', 'Nehru Cloth Merchants Association', 'COMMERCIAL_COMPLEX', 'Cloth Market Street', 16.516000, 80.624500, 'NODE_W06_A', 'Second floor stairs access behind Bank of Baroda'),
('LM_012', 'VMC_W06', 'Samarangam Chowk Police Outpost', 'GOVERNMENT', 'Samarangam Centre', 16.513500, 80.625500, 'NODE_W06_B', 'Clear landmark for navigating northern alleys'),
('LM_013', 'VMC_W07', 'Big Bazaar Governorpet Mall', 'COMMERCIAL_COMPLEX', 'Prakasam Road, Governorpet', 16.512600, 80.629500, 'NODE_W07_A', 'Basement visitor parking available'),
('LM_014', 'VMC_W07', 'Sankar Towers Apartments', 'APARTMENT_COMMUNITY', 'Arundel Street, Governorpet', 16.514000, 80.630800, 'NODE_W07_B', 'Block B lift available for AC equipment transport'),
('LM_015', 'VMC_W08', 'Victoria Jubilee Archaeological Museum', 'GOVERNMENT', 'Bandar Road, Besant Road Point', 16.508800, 80.635000, 'NODE_W08_B', 'Main road frontage landmark'),
('LM_016', 'VMC_W08', 'Besant Road Electronics Hub', 'COMMERCIAL_COMPLEX', 'Besant Road Spine', 16.510200, 80.633800, 'NODE_W08_A', 'Primary wholesale electronics spare parts hub'),
('LM_017', 'VMC_W09', 'Arundalpet Head Post Office', 'GOVERNMENT', 'Post Office Road, Arundalpet', 16.515500, 80.632500, 'NODE_W09_A', 'Public parking available along western perimeter'),
('LM_018', 'VMC_W09', 'Pushpa Hotel Intersection', 'COMMERCIAL_COMPLEX', 'Buckinghampet Centre', 16.518000, 80.634500, 'NODE_W09_B', 'Key intersection for north-south ward traversal'),
('LM_019', 'VMC_W10', 'Pioneer Heart Hospital Clinics', 'HOSPITAL', 'Suryaraopet Medical Corridor', 16.505800, 80.640500, 'NODE_W10_B', 'Emergency ramp clear zone; park at rear lot'),
('LM_020', 'VMC_W10', 'Sri Venkateswara Swamy Temple', 'RELIGIOUS', 'Temple Street, Suryaraopet', 16.508000, 80.638800, 'NODE_W10_A', 'Quiet residential lane parking'),
('LM_021', 'VMC_W11', 'Trendset Mall & Multiplex', 'COMMERCIAL_COMPLEX', 'Mahatma Gandhi Road, Labbipet', 16.503600, 80.642500, 'NODE_W11_A', 'Service lift accessible from rear loading dock'),
('LM_022', 'VMC_W11', 'Gateway Hotel Vijayawada', 'COMMERCIAL_COMPLEX', 'MG Road Commercial Node', 16.501800, 80.645000, 'NODE_W11_B', 'Security screening for technician toolbags'),
('LM_023', 'VMC_W12', 'Moghalrajpuram Cave Temple Monument', 'RELIGIOUS', 'Cave Road, Moghalrajpuram', 16.507300, 80.651500, 'NODE_W12_A', 'Heritage zone perimeter parking'),
('LM_024', 'VMC_W12', 'Siddhartha Academy of General & Tech Education', 'COMMERCIAL_COMPLEX', 'Siddhartha Nagar Gate', 16.504500, 80.653500, 'NODE_W12_B', 'Main campus security gate register'),
('LM_025', 'VMC_W13', 'Pinnamaneni Polyclinic', 'HOSPITAL', 'Polyclinic Road', 16.501500, 80.655500, 'NODE_W13_A', 'Doctors quarters block access via Gate 3'),
('LM_026', 'VMC_W13', 'Siddhartha Medical College Staff Quarters', 'APARTMENT_COMMUNITY', 'Tikkle Road Extension', 16.498800, 80.656800, 'NODE_W13_B', 'Residential pass checked at boom barrier'),
('LM_027', 'VMC_W14', 'Benz Circle Elevated Corridor Underpass', 'GOVERNMENT', 'Benz Circle Flyover Junction', 16.498900, 80.659500, 'NODE_W14_A', 'Central traffic intersection of Vijayawada'),
('LM_028', 'VMC_W14', 'Novotel Hotel Benz Circle', 'COMMERCIAL_COMPLEX', 'Near Varun Motors, Benz Circle', 16.496800, 80.661500, 'NODE_W14_B', 'Service entry through basement ramp 2'),
('LM_029', 'VMC_W15', 'Zilla Parishad High School Patamata', 'GOVERNMENT', 'Pantakaluva Road', 16.494500, 80.662800, 'NODE_W15_A', 'Two-wheeler shed near sports ground'),
('LM_030', 'VMC_W15', 'NTR Circle Commercial Arcade', 'COMMERCIAL_COMPLEX', 'High School Road', 16.492800, 80.665800, 'NODE_W15_B', 'Convenient spare parts exchange pickup point'),
('LM_031', 'VMC_W16', 'Time Hospital Multi-Speciality', 'HOSPITAL', 'Patamata Lanka Arterial', 16.488800, 80.672500, 'NODE_W16_B', 'Rear ambulance bay clearance mandatory'),
('LM_032', 'VMC_W16', 'Auto Nagar Entrance Welcome Arch', 'GOVERNMENT', 'MG Road to Auto Nagar Link', 16.491200, 80.670000, 'NODE_W16_A', 'Industrial gate checkpoint'),
('LM_033', 'VMC_W17', 'APIIC Industrial Estate Zonal Office', 'GOVERNMENT', '100 Feet Industrial Road', 16.496800, 80.681500, 'NODE_W17_A', 'FixConnect Central Logistics Depot opposite gate'),
('LM_034', 'VMC_W17', 'Auto Nagar Heavy Vehicle Maintenance Shed', 'COMMERCIAL_COMPLEX', 'Plot 45, Phase 1 Auto Nagar', 16.499800, 80.684800, 'NODE_W17_B', 'Wide industrial access for commercial AC service vans'),
('LM_035', 'VMC_W18', 'Auto Nagar Wholesale HVAC Spares Depot', 'COMMERCIAL_COMPLEX', 'Spares Corridor Road', 16.501800, 80.688800, 'NODE_W18_A', 'Central stocking warehouse for compressors and gas cylinders'),
('LM_036', 'VMC_W18', 'Railway Diesel Shed Workshop', 'GOVERNMENT', 'Diesel Shed Road', 16.504800, 80.691500, 'NODE_W18_B', 'Industrial perimeter with dedicated motorcycle parking');

-- Total landmark navigation points: 36 high-precision operational points
