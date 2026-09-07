-- =========================================================================
-- FIXCONNECT - Comprehensive OEM Spare Parts Catalog Database (database/comprehensive_parts_catalog.sql)
-- Complete inventory ledger with genuine manufacturer SKUs, HSN tax classifications,
-- brand compatibility cross-references, wholesale costs, retail pricing, and warehouse racks.
-- =========================================================================

CREATE TABLE IF NOT EXISTS spare_parts_inventory (
    id VARCHAR(30) PRIMARY KEY,
    part_sku VARCHAR(50) NOT NULL UNIQUE,
    part_name VARCHAR(150) NOT NULL,
    category VARCHAR(50) NOT NULL,
    hsn_code VARCHAR(15) NOT NULL,
    compatible_brands VARCHAR(255) NOT NULL,
    compatible_models TEXT NOT NULL,
    unit_base_price DECIMAL(10, 2) NOT NULL,
    gst_rate DECIMAL(5, 2) DEFAULT 18.00,
    retail_mrp DECIMAL(10, 2) NOT NULL,
    stock_quantity INT DEFAULT 25,
    reorder_level INT DEFAULT 5,
    warehouse_zone VARCHAR(50) DEFAULT 'Vijayawada Central Warehouse - Auto Nagar',
    shelf_location VARCHAR(30) DEFAULT 'RACK-A1-BIN4',
    warranty_months INT DEFAULT 6,
    is_oem_certified BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 1. WASHING MACHINE SPARE PARTS
INSERT INTO spare_parts_inventory (id, part_sku, part_name, category, hsn_code, compatible_brands, compatible_models, unit_base_price, retail_mrp, stock_quantity, shelf_location) VALUES
('PRT-WM-101', 'VAL-WM-SNG-220', 'Single Solenoid Water Intake Valve 220V', 'Washing Machine', '84509000', 'Samsung, Whirlpool, Godrej', 'Semi-Automatic and Top Load washers 6.0kg-7.5kg', 450.00, 531.00, 60, 'WM-VLV-01'),
('PRT-WM-102', 'VAL-WM-DBL-220', 'Dual Solenoid Water Inlet Valve Assembly', 'Washing Machine', '84509000', 'Samsung, LG, Bosch, IFB', 'Fully Automatic Front Load models with Hot/Cold inlet', 750.00, 885.00, 45, 'WM-VLV-02'),
('PRT-WM-103', 'VAL-WM-TRP-220', 'Triple Solenoid Dispenser Valve 220V', 'Washing Machine', '84509000', 'Bosch, Siemens, IFB', 'EcoSilence & Senator series front load washing machines', 1150.00, 1357.00, 30, 'WM-VLV-03'),
('PRT-WM-104', 'PMP-WM-DRN-30W', 'Direct Drive Synchronous Drain Pump 30W', 'Washing Machine', '84509000', 'Samsung, LG, Whirlpool, IFB', 'Universal bayonet mount 3-hole drain evacuation pump', 950.00, 1121.00, 50, 'WM-PMP-01'),
('PRT-WM-105', 'PMP-WM-DRN-BOS', 'Bosch Front Load Drain Pump Motor with Coin Trap', 'Washing Machine', '84509000', 'Bosch, Siemens', 'Serie 4, Serie 6, Serie 8 Front Load washers', 1450.00, 1711.00, 25, 'WM-PMP-02'),
('PRT-WM-106', 'PRS-WM-FRQ-SEN', 'Electronic Frequency Water Level Pressure Sensor', 'Washing Machine', '84509000', 'LG, Samsung, Whirlpool', 'Digital Inverter & TurboDrum top/front load washers', 520.00, 613.60, 40, 'WM-SEN-01'),
('PRT-WM-107', 'SWI-WM-DOOR-LCK', 'PTC Thermal Bi-metal Door Interlock Switch', 'Washing Machine', '84509000', 'Samsung, LG, IFB', 'Front load automatic door lock latch receiver', 680.00, 802.40, 35, 'WM-LCK-01'),
('PRT-WM-108', 'SWI-WM-EMG-LCK', 'Electromagnetic Instantaneous Solenoid Door Lock', 'Washing Machine', '84509000', 'Bosch, Siemens', 'VarioPerfect and i-DOS front load models', 1250.00, 1475.00, 20, 'WM-LCK-02'),
('PRT-WM-109', 'SHK-WM-ABS-100N', 'Friction Tub Suspension Shock Absorber Strut 100N', 'Washing Machine', '84509000', 'Samsung, LG, Bosch, IFB', 'Universal 100N 10mm pin hydraulic friction dampers (Pair)', 680.00, 802.40, 55, 'WM-SUS-01'),
('PRT-WM-110', 'SHK-WM-ABS-120N', 'Heavy Duty Suspension Strut 120N', 'Washing Machine', '84509000', 'Bosch, IFB 8kg-10kg', 'Heavy commercial grade dampening struts for 8kg+ drums (Pair)', 850.00, 1003.00, 30, 'WM-SUS-02'),
('PRT-WM-111', 'BLT-WM-DRV-EPJ', 'Poly-V Ribbed Drive Belt 5EPJ1225', 'Washing Machine', '84509000', 'Whirlpool, IFB, Samsung', 'Belt drive front load and semi-automatic spinners', 380.00, 448.40, 75, 'WM-BLT-01'),
('PRT-WM-112', 'BLT-WM-DRV-4PJE', 'Hutchinson Poly-V Drive Belt 4PJE1207', 'Washing Machine', '84509000', 'Bosch, Siemens', 'Bosch Classixx and Maxx series belt', 420.00, 495.60, 45, 'WM-BLT-02'),
('PRT-WM-113', 'HTR-WM-CAL-2000', 'Tubular Water Immersion Heater 2000W with NTC Port', 'Washing Machine', '85168000', 'Samsung, LG, IFB, Bosch', 'Nickel-chromium sheath element with built-in thermal fuse', 850.00, 1003.00, 35, 'WM-HTR-01'),
('PRT-WM-114', 'SEN-WM-NTC-20K', 'NTC Temperature Sensor Probe 20k Ohms', 'Washing Machine', '84509000', 'IFB, Bosch, Samsung', 'Direct tub water temperature probe with rubber seal', 280.00, 330.40, 60, 'WM-SEN-02'),
('PRT-WM-115', 'CAP-WM-RUN-10U', 'Motor Run Capacitor 10uF 450V AC Heavy Duty', 'Washing Machine', '85322500', 'Whirlpool, Godrej, Panasonic', 'Semi-automatic wash and spin motor starting capacitor', 180.00, 212.40, 90, 'WM-CAP-01'),
('PRT-WM-116', 'CAP-WM-DUAL-RUN', 'Dual Motor Capacitor (10uF + 5uF 450V AC)', 'Washing Machine', '85322500', 'Whirlpool, Samsung, LG', 'Integrated 4-wire dual capacitor for wash and spin tub motors', 290.00, 342.20, 80, 'WM-CAP-02'),
('PRT-WM-117', 'SPD-WM-ARM-6KG', 'Cast Aluminum Drum Spider Bracket Assembly 6kg', 'Washing Machine', '84509000', 'Samsung, LG, IFB', '3-arm stainless basket support spider with central drive shaft', 1850.00, 2183.00, 18, 'WM-SPD-01'),
('PRT-WM-118', 'BRG-WM-SET-6205', 'SKF Double Ball Bearing & Seal Kit (6205 + 6206 + Seal)', 'Washing Machine', '84821011', 'Universal all Front Load', 'High-speed double rubber sealed ball bearings with Viton seal', 750.00, 885.00, 40, 'WM-BRG-01'),
('PRT-WM-119', 'SEN-WM-HAL-LGDD', 'LG Direct Drive Hall Rotor Position Sensor 6501KW2002A', 'Washing Machine', '84509000', 'LG', 'All LG Inverter Direct Drive washing machines (F-series)', 650.00, 767.00, 50, 'WM-HAL-01'),
('PRT-WM-120', 'PCB-WM-PWR-INV', 'Universal Inverter Drive Power Board PCB', 'Washing Machine', '84509000', 'Samsung, LG', 'Main controller board with integrated IPM driver for BLDC motors', 2600.00, 3068.00, 15, 'WM-PCB-01');

-- 2. REFRIGERATOR SPARE PARTS
INSERT INTO spare_parts_inventory (id, part_sku, part_name, category, hsn_code, compatible_brands, compatible_models, unit_base_price, retail_mrp, stock_quantity, shelf_location) VALUES
('PRT-RF-101', 'RLY-RF-PTC-SNG', 'Universal 1-Pin PTC Compressor Starter Relay', 'Refrigerator', '84189900', 'Godrej, Whirlpool, Haier, Samsung', 'Single door direct cool refrigerators 180L-250L', 220.00, 259.60, 85, 'RF-RLY-01'),
('PRT-RF-102', 'RLY-RF-PTC-DBL', '4-Pin Inverter PTC Relay & Starter Assembly', 'Refrigerator', '84189900', 'LG, Samsung, Whirlpool', 'Double door frost-free inverter models', 380.00, 448.40, 70, 'RF-RLY-02'),
('PRT-RF-103', 'OLP-RF-BIM-1/4', 'Bimetal Compressor Overload Protector (1/4 HP)', 'Refrigerator', '84189900', 'Universal', 'Hermetic reciprocating compressor thermal trip protection', 160.00, 188.80, 95, 'RF-OLP-01'),
('PRT-RF-104', 'THM-RF-DEF-BIM', 'Evaporator Defrost Termination Bimetal Thermostat (-5C / +10C)', 'Refrigerator', '84189900', 'Samsung, LG, Whirlpool, Panasonic', 'Sealed waterproof pouch bimetal clip-on thermostat', 320.00, 377.60, 65, 'RF-THM-01'),
('PRT-RF-105', 'FUS-RF-THM-72C', 'Hermetic Thermal Safety Fuse 72C 250V 10A', 'Refrigerator', '85361010', 'LG, Samsung, Whirlpool', 'Evaporator defrost circuit overheat safety cutout fuse', 140.00, 165.20, 110, 'RF-FUS-01'),
('PRT-RF-106', 'HTR-RF-GLS-35W', 'Quartz Glass Radiant Defrost Heater Tube 35W-150W', 'Refrigerator', '85168000', 'Samsung, LG, Whirlpool', 'Lower evaporator drip tray defrost radiant glass tube heater', 420.00, 495.60, 45, 'RF-HTR-01'),
('PRT-RF-107', 'FAN-RF-MOT-12V', 'DC 12V Evaporator Air Circulation Fan Motor 2.5W', 'Refrigerator', '84145930', 'LG, Samsung, Whirlpool', 'Brushless DC motor with reverse polarity protection', 750.00, 885.00, 35, 'RF-FAN-01'),
('PRT-RF-108', 'TMR-RF-MEC-8HR', 'Electromechanical Defrost Timer 8 Hours / 21 Minutes', 'Refrigerator', '91070000', 'Whirlpool, Godrej, Kelvinator', 'Classic 4-terminal rotary gear defrost timer mechanism', 480.00, 566.40, 40, 'RF-TMR-01'),
('PRT-RF-109', 'THM-RF-ROT-COL', 'Rotary Cold Control Thermostat VC1 / WPF-20', 'Refrigerator', '90321010', 'Godrej, Whirlpool, Samsung Direct Cool', 'Capillary tube temperature control thermostat with dial', 340.00, 401.20, 60, 'RF-THM-02'),
('PRT-RF-110', 'DMP-RF-AIR-MOT', 'Motorized Air Damper Stepper Valve Assembly', 'Refrigerator', '84189900', 'Samsung, LG Side-by-Side', 'Dual flow motorized air duct baffle regulator', 920.00, 1085.60, 20, 'RF-DMP-01'),
('PRT-RF-111', 'DRY-RF-FLT-COP', 'Spun Copper Filter Drier with Access Charging Valve', 'Refrigerator', '84189900', 'Universal R600a / R134a', 'Molecular sieve desiccant filter drier for sealed refrigeration circuits', 180.00, 212.40, 120, 'RF-DRY-01'),
('PRT-RF-112', 'GAS-RF-CAN-R60', 'R600a Isobutane Eco-Friendly Refrigerant Canister 450g', 'Refrigerator', '29011000', 'Universal Eco Inverter models', 'High purity hydrocarbon refrigerant for modern refrigerators', 380.00, 448.40, 80, 'RF-GAS-01');

-- 3. AIR CONDITIONER SPARE PARTS
INSERT INTO spare_parts_inventory (id, part_sku, part_name, category, hsn_code, compatible_brands, compatible_models, unit_base_price, retail_mrp, stock_quantity, shelf_location) VALUES
('PRT-AC-101', 'CAP-AC-RUN-45U', 'Dual Motor Run Capacitor (45uF + 5uF 440V AC)', 'Air Conditioner', '85322500', 'Voltas, Blue Star, LG, Carrier', '1.5 Ton split and window AC compressor run capacitor', 520.00, 613.60, 70, 'AC-CAP-01'),
('PRT-AC-102', 'CAP-AC-RUN-35U', 'Dual Motor Run Capacitor (35uF + 4uF 440V AC)', 'Air Conditioner', '85322500', 'Voltas, Daikin, Blue Star, Lloyd', '1.0 Ton split AC outdoor compressor unit', 440.00, 519.20, 60, 'AC-CAP-02'),
('PRT-AC-103', 'CAP-AC-RUN-55U', 'Heavy Duty Capacitor (55uF + 6uF 440V AC)', 'Air Conditioner', '85322500', 'Carrier, Voltas, O General', '2.0 Ton split AC outdoor condenser unit', 650.00, 767.00, 40, 'AC-CAP-03'),
('PRT-AC-104', 'SEN-AC-THM-10K', 'Indoor Ambient & Evaporator Coil Copper Sensor Set (10k)', 'Air Conditioner', '90321010', 'Voltas, LG, Blue Star, Daikin', 'Matched pair room air and copper tube thermistors', 320.00, 377.60, 85, 'AC-SEN-01'),
('PRT-AC-105', 'FAN-AC-MOT-BLW', 'Indoor Cross-Flow Blower Fan Motor 3-Speed 25W', 'Air Conditioner', '84145930', 'Voltas, LG, Samsung, Whirlpool', 'Split AC indoor quiet air delivery motor', 1250.00, 1475.00, 25, 'AC-FAN-01'),
('PRT-AC-106', 'FAN-AC-OUT-45W', 'Outdoor Condenser Axial Fan Motor 45W-65W', 'Air Conditioner', '84145930', 'Voltas, Blue Star, Carrier, Lloyd', 'Heavy outdoor weatherproof copper-wound fan motor', 1650.00, 1947.00, 20, 'AC-FAN-02'),
('PRT-AC-107', 'PCB-AC-UNI-INV', 'Universal Split Inverter AC Controller Motherboard Kit', 'Air Conditioner', '84159000', 'Universal Inverter Split ACs', 'Complete indoor/outdoor matched PCB kit with remote control', 3400.00, 4012.00, 15, 'AC-PCB-01'),
('PRT-AC-108', 'RMT-AC-UNI-LCD', 'Universal Split AC Remote Control with Backlight LCD', 'Air Conditioner', '85437099', 'All 100+ AC Brands', 'Multi-code universal remote with memory chip', 350.00, 413.00, 90, 'AC-RMT-01'),
('PRT-AC-109', 'GAS-AC-CYL-R32', 'R32 Refrigerant Gas Cylinder Refill 3kg', 'Air Conditioner', '29033990', 'Daikin, Voltas, LG, Panasonic', 'High-efficiency low-GWP pure difluoromethane gas', 2100.00, 2478.00, 25, 'AC-GAS-01'),
('PRT-AC-110', 'CON-AC-MAG-30A', 'Heavy Duty Single Pole Contactor Relay 30A 240V', 'Air Conditioner', '85364900', 'Carrier, Blue Star, Voltas Ductables', 'Outdoor compressor power switching magnetic contactor', 580.00, 684.40, 35, 'AC-CON-01');

-- 4. MICROWAVE OVEN SPARE PARTS
INSERT INTO spare_parts_inventory (id, part_sku, part_name, category, hsn_code, compatible_brands, compatible_models, unit_base_price, retail_mrp, stock_quantity, shelf_location) VALUES
('PRT-MW-101', 'MAG-MW-2M214', 'Universal Microwave High-Voltage Magnetron 2M214 900W', 'Microwave', '85407100', 'LG, Samsung, IFB, Whirlpool, Godrej', 'Standard 4-hole mounting vacuum radiation tube emitter', 1350.00, 1593.00, 30, 'MW-MAG-01'),
('PRT-MW-102', 'CAP-MW-HVT-091', 'High Voltage Capacitor 0.91uF 2100V AC with Internal Resistor', 'Microwave', '85322500', 'All Microwave Ovens', 'Oil-filled high voltage pulse capacitor with 10M bleed resistor', 420.00, 495.60, 50, 'MW-CAP-01'),
('PRT-MW-103', 'DIO-MW-HVT-CL0', 'High Voltage Rectifier Diode CL04-12 12kV 350mA', 'Microwave', '85411000', 'Universal', 'Fast recovery high voltage silicon diode assembly', 150.00, 177.00, 95, 'MW-DIO-01'),
('PRT-MW-104', 'MOT-MW-TRN-21V', 'Turntable Synchronous Drive Motor 21V / 230V 5/6 RPM', 'Microwave', '85011019', 'LG, Samsung, IFB', 'Glass plate rotary gear motor with D-shaft', 380.00, 448.40, 60, 'MW-MOT-01'),
('PRT-MW-105', 'MIC-MW-SHT-WVE', 'Mica Waveguide Cover Sheet (130mm x 120mm)', 'Microwave', '68141000', 'Universal', 'Heat-resistant insulating mica barrier sheet against grease splash', 120.00, 141.60, 120, 'MW-MIC-01'),
('PRT-MW-106', 'SWI-MW-DOOR-MIC', 'Microswitch Door Interlock Set (Primary, Secondary, Monitor)', 'Microwave', '85365020', 'All Brands', 'Set of 3 safety microswitches with heavy silver contacts (16A)', 280.00, 330.40, 75, 'MW-SWI-01');

-- 5. WATER PURIFIER (RO) SPARE PARTS
INSERT INTO spare_parts_inventory (id, part_sku, part_name, category, hsn_code, compatible_brands, compatible_models, unit_base_price, retail_mrp, stock_quantity, shelf_location) VALUES
('PRT-RO-101', 'MEM-RO-FIL-75G', '75 GPD Thin Film Composite (TFC) RO Membrane', 'Water Purifier', '84212190', 'Kent, Aquaguard, Pureit, Livpure', '96% salt rejection membrane for TDS up to 1500 ppm', 850.00, 1003.00, 50, 'RO-MEM-01'),
('PRT-RO-102', 'MEM-RO-FIL-100', '100 GPD High Flow TFC RO Membrane', 'Water Purifier', '84212190', 'Kent, Havells, AO Smith', 'High flow membrane for commercial and heavy domestic usage', 1150.00, 1357.00, 35, 'RO-MEM-02'),
('PRT-RO-103', 'PMP-RO-BST-24V', 'RO Diaphragm Booster Pump 24V DC 100 PSI (Kemflo/Grand Forest)', 'Water Purifier', '84135090', 'Universal All RO Models', 'Self-priming high pressure pump with solid copper motor', 1450.00, 1711.00, 30, 'RO-PMP-01'),
('PRT-RO-104', 'SMPS-RO-PWR-24', 'SMPS Power Supply Adapter 24V DC 2.5A Heavy Duty', 'Water Purifier', '85044090', 'Universal RO Systems', 'Overload & short-circuit protected DC power adapter', 550.00, 649.00, 65, 'RO-PWR-01'),
('PRT-RO-105', 'VAL-RO-SOL-24V', 'Automatic Solenoid Flush Valve 24V DC (SV)', 'Water Purifier', '84818030', 'Kent, Aquaguard, Pureit', 'Zero leakage auto-cut water inlet solenoid valve', 380.00, 448.40, 80, 'RO-VAL-01'),
('PRT-RO-106', 'FLT-RO-SED-10I', 'Spun Polypropylene 5 Micron Sediment Filter 10 Inch', 'Water Purifier', '84212190', 'All Standard Filter Housings', 'High dirt holding capacity pre-filtration candle', 160.00, 188.80, 150, 'RO-FLT-01'),
('PRT-RO-107', 'FLT-RO-CRB-BLK', 'Activated Coconut Shell Carbon Block Filter (CTO) 10 Inch', 'Water Purifier', '84212190', 'Universal RO Systems', 'Chlorine, odor and volatile organic chemical removal filter', 240.00, 283.20, 120, 'RO-FLT-02'),
('PRT-RO-108', 'LMP-RO-UV-11W', 'Philips 11W 4-Pin Germicidal UV Disinfection Tube', 'Water Purifier', '85394900', 'Kent Grand, Pride, Mineral RO', '254nm ultraviolet germicidal irradiation lamp', 380.00, 448.40, 70, 'RO-LMP-01');

-- 6. TELEVISION & AUDIO-VISUAL SPARE PARTS
INSERT INTO spare_parts_inventory (id, part_sku, part_name, category, hsn_code, compatible_brands, compatible_models, unit_base_price, retail_mrp, stock_quantity, shelf_location) VALUES
('PRT-TV-101', 'LED-TV-STR-32I', 'LED Backlight Strip Array 32 Inch (3 Strips x 6 LEDs 6V)', 'Television', '85287200', 'LG, Samsung, Sony, Mi, TCL', 'Aluminum substrate high-lumen backlight replacement array', 850.00, 1003.00, 45, 'TV-LED-01'),
('PRT-TV-102', 'LED-TV-STR-43I', 'LED Backlight Strip Array 43 Inch (4 Strips x 8 LEDs 3V)', 'Television', '85287200', 'Samsung, LG, Sony, Vu, OnePlus', 'Even-spread optical lens LED array with thermal tape', 1350.00, 1593.00, 30, 'TV-LED-02'),
('PRT-TV-103', 'LED-TV-STR-55I', 'LED Backlight Strip Array 55 Inch 4K UHD Set', 'Television', '85287200', 'Sony Bravia, Samsung Crystal, LG UHD', 'Full array replacement strips for 55 inch panels', 2100.00, 2478.00, 20, 'TV-LED-03'),
('PRT-TV-104', 'PCB-TV-PWR-UNI', 'Universal LED TV Power Supply Motherboard (12V / 24V Output)', 'Television', '85287200', 'Universal 32-55 Inch TVs', 'Integrated SMPS board with LED backlight driver', 1450.00, 1711.00, 25, 'TV-PCB-01'),
('PRT-TV-105', 'TCN-TV-BRD-FHD', 'Universal FHD T-Con Timing Controller Board', 'Television', '85287200', 'BOE, LG Display, Samsung Panels', 'High-speed LVDS timing driver with gamma correction', 1200.00, 1416.00, 20, 'TV-TCN-01');

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_parts_sku ON spare_parts_inventory(part_sku);
CREATE INDEX IF NOT EXISTS idx_parts_category ON spare_parts_inventory(category);
CREATE INDEX IF NOT EXISTS idx_parts_stock ON spare_parts_inventory(stock_quantity);
