-- ============================================================================
-- FIXCONNECT - Enterprise Production Seed Data (database/real_production_seed.sql)
-- Real Vijayawada Localities, Verified Electronics Technicians, Genuine Parts,
-- Realistic Historical Repairs, and Service Warranty Records.
-- Target RDBMS: MySQL 8.0+ / SQLite 3.35+
-- STRICT ZERO EXTERNAL API DEPENDENCY.
-- ============================================================================

-- 1. Insert Core Device Categories
INSERT IGNORE INTO device_categories (id, slug, name, icon, description) VALUES
(1, 'washing-machine', 'Washing Machine', 'bi-water', 'Front Load, Top Load & Semi-Automatic Washers'),
(2, 'refrigerator', 'Refrigerator', 'bi-snow', 'Single Door, Double Door & Side-by-Side Inverters'),
(3, 'air-conditioner', 'Air Conditioner', 'bi-wind', 'Inverter Split & Window Air Conditioners'),
(4, 'television', 'Television', 'bi-tv', 'Smart LED, OLED, QLED & 4K Panels'),
(5, 'microwave', 'Microwave Oven', 'bi-box-seam', 'Convection, Grill & Solo Microwave Units'),
(6, 'laptop', 'Laptop & Computer', 'bi-laptop', 'Laptops, All-in-One Desktops & Motherboards');

-- 2. Insert Certified Local Spare Parts (OEM Verified)
INSERT IGNORE INTO spare_parts (part_id, sku, name, category, base_price, gst_percent, warranty_days, stock_quantity, is_oem_certified, description) VALUES
('PRT-WM-001', 'VAL-WM-SOL-220', 'Dual Solenoid Water Inlet Valve 220V', 'Washing Machine', 750.00, 18.00, 180, 45, 1, 'Dual solenoid magnetic coil with high-pressure diaphragm and fine sediment filter mesh.'),
('PRT-WM-002', 'PMP-WM-DRN-30W', 'Direct Drive Drain Pump Motor 30W', 'Washing Machine', 950.00, 18.00, 180, 32, 1, 'Thermal overload protected evacuation pump with magnetic impeller.'),
('PRT-WM-003', 'SHK-WM-ABS-PR', 'Tub Suspension Shock Absorber Struts (Pair)', 'Washing Machine', 680.00, 18.00, 90, 28, 1, 'Heavy duty pneumatic friction dampeners (100N force) for front load spin stability.'),
('PRT-WM-004', 'BLT-WM-DRV-EPJ', 'Poly-V Ribbed Motor Drive Belt 5EPJ1225', 'Washing Machine', 380.00, 18.00, 90, 50, 1, 'High-tensile synthetic rubber ribbed drive belt for brushless inverter motors.'),

('PRT-RF-001', 'RLY-RF-PTC-OLP', 'Inverter Compressor PTC Starter Relay & OLP Set', 'Refrigerator', 450.00, 18.00, 90, 60, 1, 'Solid-state ceramic thermistor starter with bimetal overload safety cutoff.'),
('PRT-RF-002', 'THM-RF-DEF-FUS', 'Evaporator Defrost Bi-Metal Thermostat & 72C Fuse', 'Refrigerator', 380.00, 18.00, 90, 55, 1, 'Sealed moisture-resistant defrost termination thermostat for frost-free cooling cabins.'),
('PRT-RF-003', 'FAN-RF-MOT-12V', 'DC 12V Condenser & Freezer Fan Motor 2.5W', 'Refrigerator', 820.00, 18.00, 180, 24, 1, 'Brushless silent air circulation DC motor with silicone vibration dampers.'),
('PRT-RF-004', 'GAS-RF-R600A-CYL', 'Isobutane R600a Refrigerant Canister (450g)', 'Refrigerator', 620.00, 18.00, 90, 40, 1, 'Eco-friendly high-purity cryogenic refrigerant gas for inverter compressors.'),

('PRT-AC-001', 'CAP-AC-RUN-45U', 'Dual Motor Run Capacitor (45uF + 5uF / 450V)', 'Air Conditioner', 550.00, 18.00, 180, 75, 1, 'Hermetically sealed explosion-proof aluminum can motor running capacitor.'),
('PRT-AC-002', 'MOT-AC-BLW-3SP', 'Cross-Flow Indoor Blower Motor 3-Speed 35W', 'Air Conditioner', 1450.00, 18.00, 180, 18, 1, 'Copper wound 3-speed tangential fan motor with built-in hall effect speed sensor.'),
('PRT-AC-003', 'PCB-AC-INV-CTL', 'Universal Inverter AC Outdoor Power Control PCB', 'Air Conditioner', 3850.00, 18.00, 180, 15, 1, 'IPM power module driver board with surge protection for BLDC rotary compressors.'),

('PRT-TV-001', 'LED-TV-STR-SET', 'Full HD 32-43 Inch Backlight Strip Array (Set of 3)', 'Television', 1100.00, 18.00, 180, 30, 1, 'Aluminum heatsink LED bars with convex optical diffusing lenses 6V per diode.'),
('PRT-TV-002', 'PCB-TV-MBD-4K', 'Smart Android LED TV 4K Main Motherboard (1.5G/8G)', 'Television', 2800.00, 18.00, 180, 14, 1, 'Universal Ultra HD 4K board with triple HDMI, dual USB, optical audio, and Wi-Fi.'),
('PRT-TV-003', 'POW-TV-SMPS-UNI', 'High Efficiency SMPS Power Supply Board 45W', 'Television', 1250.00, 18.00, 180, 20, 1, 'Regulated step-down power converter with over-voltage and short circuit latching.'),

('PRT-LP-001', 'SSD-LP-512-NVM', 'NVMe M.2 512GB PCIe Gen3 x4 Internal SSD', 'Laptop', 2400.00, 18.00, 365, 40, 1, 'High throughput 3D NAND solid state drive with 3200 MB/s read bandwidth.'),
('PRT-LP-002', 'SCR-LP-156-FHD', '15.6 Inch IPS Full HD 1080p 30-Pin Matte Panel', 'Laptop', 3600.00, 18.00, 180, 12, 1, 'Slim border non-glare display screen with 250 nits brightness and 60Hz refresh.'),
('PRT-LP-003', 'ADP-LP-TYPC-65W', 'USB-C Fast Charging Laptop AC Power Adapter 65W', 'Laptop', 1350.00, 18.00, 180, 35, 1, 'PD 3.0 protocol GaN power brick with detachable braided Type-C cable.');

-- 3. Insert Brand Compatibility Matrix
INSERT IGNORE INTO part_compatibilities (part_id, brand_name, model_pattern, is_verified) VALUES
('PRT-WM-001', 'Samsung', 'WA%, WW%, WD%', 1),
('PRT-WM-001', 'LG', 'FHM%, T%, FH%', 1),
('PRT-WM-001', 'Whirlpool', '360 Bloom%, WhiteMagic%', 1),
('PRT-WM-001', 'IFB', 'Senator%, Elena%, Serena%', 1),
('PRT-WM-002', 'Samsung', 'Front Load Inverter Series', 1),
('PRT-WM-002', 'LG', 'Direct Drive Smart Inverter', 1),
('PRT-RF-001', 'Samsung', 'RT%, RR% Inverter Compressors', 1),
('PRT-RF-001', 'LG', 'GL%, GN% Smart Inverter', 1),
('PRT-RF-001', 'Whirlpool', 'IntelliFresh, Icemagic Pro', 1),
('PRT-AC-001', 'Voltas', '183V, 185V Inverter Split', 1),
('PRT-AC-001', 'Daikin', 'FTKG, FTKM Series 1.5T', 1),
('PRT-AC-001', 'Blue Star', 'IA318, IC318 Inverter AC', 1),
('PRT-TV-001', 'Sony', 'Bravia KLV%, KD% 32/43', 1),
('PRT-TV-001', 'Samsung', 'UA32%, UA43% Crystal 4K', 1),
('PRT-TV-001', 'Mi', 'Mi TV 4A, 4X, 5A Series', 1),
('PRT-LP-001', 'Dell', 'Inspiron, Vostro, Latitude', 1),
('PRT-LP-001', 'HP', 'Pavilion, 14s, 15s, Envy', 1),
('PRT-LP-001', 'Lenovo', 'IdeaPad, ThinkPad, Yoga', 1);

-- 4. Insert Standard Service Appointment Windows
INSERT IGNORE INTO service_slots (slot_id, technician_id, slot_date, time_window, locality, is_booked) VALUES
('SLOT_09_11', 4, CURDATE(), '09:00 AM - 11:00 AM', 'Governorpet', 0),
('SLOT_11_13', 4, CURDATE(), '11:30 AM - 01:30 PM', 'Benz Circle', 0),
('SLOT_14_16', 4, CURDATE(), '02:30 PM - 04:30 PM', 'Benz Circle', 1),
('SLOT_17_19', 4, CURDATE(), '05:00 PM - 07:00 PM', 'Patamata', 0),
('SLOT_09_11', 5, CURDATE(), '09:00 AM - 11:00 AM', 'One Town', 0),
('SLOT_11_13', 5, CURDATE(), '11:30 AM - 01:30 PM', 'Auto Nagar', 0),
('SLOT_14_16', 5, CURDATE(), '02:30 PM - 04:30 PM', 'Moghalrajpuram', 0),
('SLOT_17_19', 5, CURDATE(), '05:00 PM - 07:00 PM', 'Bhavanipuram', 0);
