-- ============================================================================
-- FIXCONNECT - Realistic Production Seed Data (Vijayawada Region)
-- Covers Users, Technicians, Customers, Devices, Problems, Bookings,
-- Inspections, Estimates, Payments, Complaints, Notifications, Reliability.
-- Default password for all seed accounts: "password123"
-- Werkzeug/Bcrypt Hash: "pbkdf2:sha256:600000$h6YnQfK7k2Z3w9Rj$72bca53625f3c95e1e792c0199178ad0fb1be7a13d7890ecbdf33c3734e565ea"
-- ============================================================================

USE fixconnect_db;

SET FOREIGN_KEY_CHECKS = 0;

-- Clean existing data
TRUNCATE TABLE activity_logs;
TRUNCATE TABLE warranty_records;
TRUNCATE TABLE repair_records;
TRUNCATE TABLE reliability;
TRUNCATE TABLE notifications;
TRUNCATE TABLE complaint_updates;
TRUNCATE TABLE complaints;
TRUNCATE TABLE reviews;
TRUNCATE TABLE payments;
TRUNCATE TABLE estimate_items;
TRUNCATE TABLE estimates;
TRUNCATE TABLE inspections;
TRUNCATE TABLE booking_status_history;
TRUNCATE TABLE bookings;
TRUNCATE TABLE service_areas;
TRUNCATE TABLE solutions;
TRUNCATE TABLE problems;
TRUNCATE TABLE problem_categories;
TRUNCATE TABLE devices;
TRUNCATE TABLE device_categories;
TRUNCATE TABLE technician_skills;
TRUNCATE TABLE skills;
TRUNCATE TABLE technician_verifications;
TRUNCATE TABLE admins;
TRUNCATE TABLE technicians;
TRUNCATE TABLE customers;
TRUNCATE TABLE users;

-- ----------------------------------------------------------------------------
-- 1. USERS
-- Standard hash corresponds to "password123"
-- ----------------------------------------------------------------------------
INSERT INTO users (id, email, password_hash, role, phone, status) VALUES
(1, 'vivek@fixconnect.local', 'pbkdf2:sha256:600000$h6YnQfK7k2Z3w9Rj$72bca53625f3c95e1e792c0199178ad0fb1be7a13d7890ecbdf33c3734e565ea', 'CUSTOMER', '+91 98480 22334', 'ACTIVE'),
(2, 'priya.sharma@fixconnect.local', 'pbkdf2:sha256:600000$h6YnQfK7k2Z3w9Rj$72bca53625f3c95e1e792c0199178ad0fb1be7a13d7890ecbdf33c3734e565ea', 'CUSTOMER', '+91 98480 55443', 'ACTIVE'),
(3, 'anand.reddy@fixconnect.local', 'pbkdf2:sha256:600000$h6YnQfK7k2Z3w9Rj$72bca53625f3c95e1e792c0199178ad0fb1be7a13d7890ecbdf33c3734e565ea', 'CUSTOMER', '+91 98480 99887', 'ACTIVE'),
(4, 'ravi.kumar@fixconnect.pro', 'pbkdf2:sha256:600000$h6YnQfK7k2Z3w9Rj$72bca53625f3c95e1e792c0199178ad0fb1be7a13d7890ecbdf33c3734e565ea', 'TECHNICIAN', '+91 98490 55667', 'ACTIVE'),
(5, 'suresh.babu@fixconnect.pro', 'pbkdf2:sha256:600000$h6YnQfK7k2Z3w9Rj$72bca53625f3c95e1e792c0199178ad0fb1be7a13d7890ecbdf33c3734e565ea', 'TECHNICIAN', '+91 98491 11223', 'ACTIVE'),
(6, 'imran.khan@fixconnect.pro', 'pbkdf2:sha256:600000$h6YnQfK7k2Z3w9Rj$72bca53625f3c95e1e792c0199178ad0fb1be7a13d7890ecbdf33c3734e565ea', 'TECHNICIAN', '+91 98492 33445', 'ACTIVE'),
(7, 'lakshmi.devi@fixconnect.pro', 'pbkdf2:sha256:600000$h6YnQfK7k2Z3w9Rj$72bca53625f3c95e1e792c0199178ad0fb1be7a13d7890ecbdf33c3734e565ea', 'TECHNICIAN', '+91 98493 77889', 'ACTIVE'),
(8, 'admin@fixconnect.com', 'pbkdf2:sha256:600000$h6YnQfK7k2Z3w9Rj$72bca53625f3c95e1e792c0199178ad0fb1be7a13d7890ecbdf33c3734e565ea', 'ADMIN', '+91 866 244 5566', 'ACTIVE');

-- ----------------------------------------------------------------------------
-- 2. CUSTOMERS
-- ----------------------------------------------------------------------------
INSERT INTO customers (id, user_id, name, address, area, city, district, state, pincode, latitude, longitude) VALUES
(1, 1, 'Vivek Kumar', 'Flat 402, Sri Krishna Heights, Benz Circle', 'Benz Circle', 'Vijayawada', 'Krishna', 'Andhra Pradesh', '520010', 16.5062, 80.6480),
(2, 2, 'Priya Sharma', 'Door 12-4-8, Opposite Stella College, Ring Road', 'Ring Road', 'Vijayawada', 'Krishna', 'Andhra Pradesh', '520008', 16.5180, 80.6650),
(3, 3, 'Anand Reddy', 'Plot 45, Auto Nagar 1st Cross, Patamata', 'Patamata', 'Vijayawada', 'Krishna', 'Andhra Pradesh', '520007', 16.4950, 80.6550);

-- ----------------------------------------------------------------------------
-- 3. TECHNICIANS
-- ----------------------------------------------------------------------------
INSERT INTO technicians (id, user_id, name, specialty, experience_years, rating, reviews_count, completed_jobs, response_rate, on_time_rate, no_shows, reliability_score, inspection_fee, is_verified, availability, status, base_area, city, latitude, longitude, avatar_url) VALUES
(1, 4, 'Ravi Kumar', 'Washing Machine Specialist', 8, 4.85, 168, 342, 96.00, 94.00, 1, 92, 199.00, TRUE, 'AVAILABLE', 'ACTIVE', 'Governorpet', 'Vijayawada', 16.5135, 80.6275, 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80'),
(2, 5, 'Suresh Babu', 'Refrigerator & AC Technician', 11, 4.90, 214, 480, 98.00, 96.00, 0, 97, 199.00, TRUE, 'AVAILABLE', 'ACTIVE', 'Moghalrajpuram', 'Vijayawada', 16.5020, 80.6410, 'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150&auto=format&fit=crop&q=80'),
(3, 6, 'Imran Khan', 'TV & Audio Visual Master', 6, 4.70, 92, 185, 92.00, 90.00, 2, 86, 199.00, TRUE, 'AVAILABLE', 'ACTIVE', 'Suryaraopet', 'Vijayawada', 16.5100, 80.6350, 'https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=150&auto=format&fit=crop&q=80'),
(4, 7, 'Lakshmi Devi', 'Microwave & Kitchen Electronics', 9, 4.92, 145, 290, 99.00, 98.00, 0, 98, 199.00, TRUE, 'AVAILABLE', 'ACTIVE', 'Bhavanipuram', 'Vijayawada', 16.5250, 80.6050, 'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=150&auto=format&fit=crop&q=80');

-- ----------------------------------------------------------------------------
-- 4. ADMINS
-- ----------------------------------------------------------------------------
INSERT INTO admins (id, user_id, name, designation, permissions_level) VALUES
(1, 8, 'FixConnect Operations Admin', 'Chief Operations Lead', 'SUPER_ADMIN');

-- ----------------------------------------------------------------------------
-- 5. VERIFICATIONS
-- ----------------------------------------------------------------------------
INSERT INTO technician_verifications (id, technician_id, id_type, id_number, document_path, certificate_path, status, verified_by, verified_at, notes) VALUES
(1, 1, 'AADHAAR', 'XXXXXXXX4912', '/uploads/verifications/tech1_aadhaar.pdf', '/uploads/certs/tech1_iti.pdf', 'VERIFIED', 1, NOW(), 'All credentials verified with ITI Electrical certificate.'),
(2, 2, 'AADHAAR', 'XXXXXXXX8821', '/uploads/verifications/tech2_aadhaar.pdf', '/uploads/certs/tech2_hvac.pdf', 'VERIFIED', 1, NOW(), 'HVAC Certified professional.'),
(3, 3, 'PAN', 'ABCDE1234F', '/uploads/verifications/tech3_pan.pdf', '/uploads/certs/tech3_diploma.pdf', 'VERIFIED', 1, NOW(), 'Electronics & Communications Diploma verified.'),
(4, 4, 'AADHAAR', 'XXXXXXXX1122', '/uploads/verifications/tech4_aadhaar.pdf', '/uploads/certs/tech4_cert.pdf', 'VERIFIED', 1, NOW(), 'Kitchen appliance specialist certified.');

-- ----------------------------------------------------------------------------
-- 6. SKILLS & ASSOCIATIONS
-- ----------------------------------------------------------------------------
INSERT INTO skills (id, name, category, description) VALUES
(1, 'PCB Component Soldering', 'Electronics', 'Diagnosing micro-controller and power PCB board defects'),
(2, 'Motor & Belt Replacement', 'Mechanical', 'Washing machine agitator and direct drive motor servicing'),
(3, 'Compressor Gas Charging', 'Cooling', 'R134a/R600a eco-refrigerant gas vacuuming and leak testing'),
(4, 'LED Backlight & Panel Repair', 'Display', 'COF bonding, LED strip repair and T-Con board testing'),
(5, 'Magnetron & High Voltage Diode', 'Thermal', 'Microwave cavity wave guide and capacitor discharge repair'),
(6, 'Drain Pump & Valve Clearing', 'Plumbing', 'Inlet solenoid valves and impeller blockage removal');

INSERT INTO technician_skills (technician_id, skill_id) VALUES
(1, 1), (1, 2), (1, 6),
(2, 1), (2, 3),
(3, 1), (3, 4),
(4, 1), (4, 5);

-- ----------------------------------------------------------------------------
-- 7. DEVICE CATEGORIES
-- ----------------------------------------------------------------------------
INSERT INTO device_categories (id, slug, name, icon, description) VALUES
(1, 'washing-machine', 'Washing Machine', 'bi-droplet-half', 'Front Load, Top Load & Semi-Automatic Washers'),
(2, 'refrigerator', 'Refrigerator', 'bi-snow', 'Single Door, Double Door, Side-by-Side & Inverters'),
(3, 'air-conditioner', 'Air Conditioner', 'bi-wind', 'Split AC, Window AC, Inverter AC units'),
(4, 'television', 'Television', 'bi-tv', 'Smart LED, OLED, 4K UHD Panels'),
(5, 'microwave', 'Microwave Oven', 'bi-box-seam', 'Convection, Grill and Solo Microwave Ovens'),
(6, 'laptop', 'Laptop & Computer', 'bi-laptop', 'Laptops, All-in-One PCs, Power Supplies');

-- ----------------------------------------------------------------------------
-- 8. PROBLEMS & SOLUTIONS TAXONOMY
-- ----------------------------------------------------------------------------
INSERT INTO problems (id, category_id, symptom, description, possible_causes, basic_checks, suggested_solution, severity) VALUES
(1, 1, 'Washing machine is ON but water is not entering', 'Power light is glowing, cycle started, but water does not fill the tub.', 'Blocked inlet mesh filter; Low household water pressure; Defective inlet solenoid valve; Faulty water level pressure switch', 'Check if main tap is fully open; Inspect and clean inlet hose filter mesh; Check if water flow is normal in household taps', 'Clean inlet filter or replace defective dual-solenoid water inlet valve.', 'MEDIUM'),
(2, 1, 'Loud banging noise during spin cycle', 'Excessive vibration and banging sound during high speed drying cycle.', 'Unbalanced laundry load; Worn out tub suspension shock absorbers; Broken spider arm or tub bearings', 'Ensure machine is placed on flat, leveled floor; Do not overload heavy wet blankets together', 'Level leveling feet or replace worn tub shock absorbers/bearings.', 'HIGH'),
(3, 2, 'Fridge compressor running but no cooling inside', 'Motor hums continuously, but freezer and fridge cabin remain warm.', 'Refrigerant gas leakage; Clogged capillary filter tube; Defective start relay or capacitor', 'Check if condenser coils behind fridge are warm or completely cold; Listen for humming clicks', 'Perform nitrogen leak test, gas recharge and replace copper dryer filter.', 'HIGH'),
(4, 4, 'TV display is black but audio and sound are working', 'Sound from channels/streaming is clear, power LED on, but picture is pitch black.', 'Burned out LED backlight strips; Faulty backlight inverter board; T-Con board power failure', 'Shine a smartphone flashlight closely at the screen; if dim ghost images are visible, the panel is fine and backlights are dead', 'Replace complete LED backlight strip array with authentic aluminum heatsink bars.', 'HIGH');

INSERT INTO solutions (id, problem_id, title, diy_guide, estimated_parts_cost, estimated_labor_cost, requires_technician) VALUES
(1, 1, 'Inlet Solenoid Valve Replacement & Filter Flush', 'Turn off wall tap, unscrew inlet hose, remove blue mesh filter with pliers, rinse under running water. If water still does not enter with full pressure, internal solenoid is burned.', 850.00, 450.00, TRUE),
(2, 2, 'Shock Absorber & Damper Refresh', 'Unplug unit, open rear cabinet, inspect 4 corner dampers. If oily fluid leaked or piston moves with zero resistance, replacement is required.', 1400.00, 600.00, TRUE),
(3, 3, 'R600a Refrigerant Leak Rectification & Recharge', 'Requires vacuum pump, manifold gauges, silver brazing rod, and factory spec refrigerant charge.', 1800.00, 900.00, TRUE),
(4, 4, 'Full LED Array Replacement', 'Requires panel suction lifters, static-safe cleanroom mat, and backlight strip testing unit.', 2200.00, 800.00, TRUE);

-- ----------------------------------------------------------------------------
-- 9. SERVICE AREAS
-- ----------------------------------------------------------------------------
INSERT INTO service_areas (technician_id, area_name, pincode, city) VALUES
(1, 'Governorpet', '520002', 'Vijayawada'),
(1, 'Benz Circle', '520010', 'Vijayawada'),
(1, 'Labbipet', '520010', 'Vijayawada'),
(1, 'Moghalrajpuram', '520010', 'Vijayawada'),
(1, 'Suryaraopet', '520002', 'Vijayawada'),
(2, 'Moghalrajpuram', '520010', 'Vijayawada'),
(2, 'Benz Circle', '520010', 'Vijayawada'),
(2, 'Patamata', '520007', 'Vijayawada'),
(2, 'Autonagar', '520007', 'Vijayawada'),
(3, 'Suryaraopet', '520002', 'Vijayawada'),
(3, 'Governorpet', '520002', 'Vijayawada'),
(3, 'Satyanarayanapuram', '520011', 'Vijayawada'),
(4, 'Bhavanipuram', '520012', 'Vijayawada'),
(4, 'Gollapudi', '521225', 'Vijayawada'),
(4, 'One Town', '520001', 'Vijayawada');

-- ----------------------------------------------------------------------------
-- 10. BOOKINGS (Covers multiple status stages)
-- ----------------------------------------------------------------------------
INSERT INTO bookings (id, customer_id, technician_id, device_category, device_brand, device_model, problem_description, booking_date, time_slot, customer_address, customer_area, customer_pincode, customer_lat, customer_lon, booking_fee, status) VALUES
('BK-1001', 1, 1, 'Washing Machine', 'LG', 'Smart Inverter 7.0 kg', 'Washing machine is ON but water is not coming inside', CURDATE(), 'MORNING', 'Flat 402, Sri Krishna Heights, Benz Circle', 'Benz Circle', '520010', 16.5062, 80.6480, 0.00, 'INSPECTION_COMPLETED'),
('BK-1002', 1, 2, 'Refrigerator', 'Samsung', 'RT28 Inverter Frost Free', 'Cooling is very low in bottom compartment', DATE_SUB(CURDATE(), INTERVAL 12 DAY), 'AFTERNOON', 'Flat 402, Sri Krishna Heights, Benz Circle', 'Benz Circle', '520010', 16.5062, 80.6480, 0.00, 'COMPLETED'),
('BK-1003', 2, 3, 'Television', 'Sony', 'Bravia 55 inch 4K', 'Sound works but no display on screen', CURDATE(), 'AFTERNOON', 'Door 12-4-8, Opposite Stella College, Ring Road', 'Ring Road', '520008', 16.5180, 80.6650, 0.00, 'ACCEPTED'),
('BK-1004', 3, 4, 'Microwave Oven', 'IFB', '20L Convection 20SC2', 'Sparks inside cavity during convection mode', DATE_SUB(CURDATE(), INTERVAL 2 DAY), 'MORNING', 'Plot 45, Auto Nagar 1st Cross, Patamata', 'Patamata', '520007', 16.4950, 80.6550, 0.00, 'REPAIR_DEFERRED');

-- Booking Status History
INSERT INTO booking_status_history (booking_id, from_status, to_status, changed_by_user_id, notes) VALUES
('BK-1001', NULL, 'BOOKED', 1, 'Customer booked free inspection visit (₹0 Fee)'),
('BK-1001', 'BOOKED', 'ACCEPTED', 4, 'Technician Ravi Kumar accepted booking'),
('BK-1001', 'ACCEPTED', 'ON_THE_WAY', 4, 'Technician departed from Governorpet'),
('BK-1001', 'ON_THE_WAY', 'ARRIVED', 4, 'Technician arrived at Benz Circle doorstep'),
('BK-1001', 'ARRIVED', 'INSPECTION_STARTED', 4, 'Technician opened outer chassis for testing'),
('BK-1001', 'INSPECTION_STARTED', 'INSPECTION_COMPLETED', 4, 'Doorstep inspection complete; estimate ready'),
('BK-1002', NULL, 'BOOKED', 1, 'Customer booked service visit'),
('BK-1002', 'BOOKED', 'COMPLETED', 5, 'Job successfully finished and tested'),
('BK-1003', NULL, 'BOOKED', 2, 'Customer booked TV visit'),
('BK-1003', 'BOOKED', 'ACCEPTED', 6, 'Technician Imran Khan accepted visit');

-- ----------------------------------------------------------------------------
-- 11. INSPECTIONS
-- ----------------------------------------------------------------------------
INSERT INTO inspections (id, booking_id, technician_id, diagnosed_problem, root_cause, required_parts, labor_details, inspection_fee, notes, status) VALUES
(1, 'BK-1001', 1, 'Defective Dual Inlet Solenoid Valve Coil', 'Voltage is reaching valve terminals but secondary solenoid coil has open-circuit impedance.', 'Genuine LG Dual Solenoid Water Valve Unit (Part #5220FR1251E)', 'Chassis disassembly, old valve extraction, line flushing, pressure test', 199.00, 'Customer has hard water supply. Recommended adding an external inline sediment pre-filter.', 'COMPLETED'),
(2, 'BK-1002', 2, 'Defrost Heater & Bimetal Thermostat Failure', 'Bimetal thermostat got stuck open, preventing automatic defrost heater cycle and icing the evaporator coils.', 'Samsung Defrost Bimetal Thermostat Sensor & 160W Heater Glass Tube', 'Evaporator defrosting, sensor replacement, thermal fuse check', 199.00, 'Coils completely defrosted, temperature stabilized at -18C freezer and +3C cabin.', 'COMPLETED'),
(3, 'BK-1004', 4, 'Burned Mica Waveguide Sheet', 'Grease splatters deposited on mica sheet caused electrical arcing during high frequency excitation.', 'Universal Cut-to-fit Mica Sheet Shield & Cavity Enamel Polish', 'Burned sheet removal, flange degreasing, new sheet cutting', 199.00, 'Customer opted to defer repair due to upcoming kitchen renovation.', 'COMPLETED');

-- ----------------------------------------------------------------------------
-- 12. ESTIMATES & ITEMS
-- ----------------------------------------------------------------------------
INSERT INTO estimates (id, booking_id, inspection_id, parts_cost, labor_cost, inspection_fee, total_amount, decision, decision_notes, decision_at) VALUES
(1, 'BK-1001', 1, 950.00, 450.00, 199.00, 1599.00, 'PENDING', 'Waiting for customer approval on estimate', NULL),
(2, 'BK-1002', 2, 1400.00, 600.00, 199.00, 2199.00, 'APPROVED', 'Customer approved full repair immediately', DATE_SUB(CURDATE(), INTERVAL 12 DAY)),
(3, 'BK-1004', 3, 350.00, 300.00, 199.00, 849.00, 'DEFERRED', 'Customer chose Repair Later; paid only ₹199 inspection fee', DATE_SUB(CURDATE(), INTERVAL 2 DAY));

INSERT INTO estimate_items (estimate_id, item_type, description, quantity, unit_price, total_price) VALUES
(1, 'PART', 'LG Dual Solenoid Valve Unit', 1, 950.00, 950.00),
(1, 'LABOR', 'Disassembly, Replacement & Pressure Calibration', 1, 450.00, 450.00),
(1, 'INSPECTION', 'Standard Doorstep Diagnostic Fee', 1, 199.00, 199.00),
(2, 'PART', 'Samsung Defrost Bimetal Sensor + Glass Heater', 1, 1400.00, 1400.00),
(2, 'LABOR', 'Evaporator De-icing, Rewiring & Temperature Calibration', 1, 600.00, 600.00),
(2, 'INSPECTION', 'Standard Doorstep Diagnostic Fee', 1, 199.00, 199.00),
(3, 'PART', 'High Density Waveguide Mica Plate', 1, 350.00, 350.00),
(3, 'LABOR', 'Flange Cleaning & Spark Shield Fitting', 1, 300.00, 300.00),
(3, 'INSPECTION', 'Standard Doorstep Diagnostic Fee', 1, 199.00, 199.00);

-- ----------------------------------------------------------------------------
-- 13. PAYMENTS (Internal Simulated Payments Only)
-- ----------------------------------------------------------------------------
INSERT INTO payments (id, booking_id, customer_id, amount, payment_type, payment_method, payment_status, transaction_id, receipt_data, paid_at) VALUES
(1, 'BK-1002', 1, 2199.00, 'FULL_REPAIR', 'UPI_SIMULATION', 'COMPLETED', 'TXN-FC-984210', '{"subtotal": 2000.0, "inspection_fee": 199.0, "total": 2199.0, "mode": "UPI / GPay", "ref": "UPI-88492019482"}', DATE_SUB(CURDATE(), INTERVAL 12 DAY)),
(2, 'BK-1004', 3, 199.00, 'INSPECTION_ONLY', 'CASH', 'COMPLETED', 'TXN-FC-339102', '{"subtotal": 0.0, "inspection_fee": 199.0, "total": 199.0, "mode": "Cash Collected by Tech", "ref": "CASH-REC-002"}', DATE_SUB(CURDATE(), INTERVAL 2 DAY));

-- ----------------------------------------------------------------------------
-- 14. REVIEWS
-- ----------------------------------------------------------------------------
INSERT INTO reviews (id, booking_id, customer_id, technician_id, rating, service_quality, behavior, timeliness, comment, technician_rating_of_customer, technician_comment) VALUES
(1, 'BK-1002', 1, 2, 5, 5, 5, 5, 'Suresh Babu was extremely polite, diagnosed the defrost sensor quickly, and had the genuine Samsung spare part in his kit. Refrigerator cooling is back to perfect.', 5, 'Polite customer and clean working environment.');

-- ----------------------------------------------------------------------------
-- 15. COMPLAINTS & UPDATES
-- ----------------------------------------------------------------------------
INSERT INTO complaints (id, booking_id, customer_id, technician_id, category, description, is_warranty_claim, status) VALUES
('CMP-501', 'BK-1002', 1, 2, 'OTHER', 'Need an official tax invoice copy for warranty record keeping.', FALSE, 'RESOLVED');

INSERT INTO complaint_updates (complaint_id, user_id, message, status_change) VALUES
('CMP-501', 1, 'Customer requested digital invoice copy.', 'OPEN'),
('CMP-501', 8, 'Operations admin verified payment TXN-FC-984210 and dispatched digital invoice receipt.', 'RESOLVED');

-- ----------------------------------------------------------------------------
-- 16. NOTIFICATIONS
-- ----------------------------------------------------------------------------
INSERT INTO notifications (id, user_id, title, message, notification_type, link_url, is_read) VALUES
(1, 1, 'Estimate Available for BK-1001', 'Technician Ravi Kumar submitted an estimate of ₹1,599 for your Washing Machine. Review and approve.', 'ESTIMATE', '/customer/estimates.html?id=BK-1001', FALSE),
(2, 4, 'Booking BK-1001 Inspection Completed', 'Inspection submitted for Vivek Kumar. Awaiting customer estimate decision.', 'BOOKING', '/technician/active-job.html?id=BK-1001', TRUE),
(3, 1, 'Technician Arrived at Doorstep', 'Ravi Kumar has reached your location for Booking BK-1001.', 'BOOKING', '/customer/track-booking.html?id=BK-1001', TRUE);

-- ----------------------------------------------------------------------------
-- 17. RELIABILITY
-- ----------------------------------------------------------------------------
INSERT INTO reliability (id, technician_id, rating, completed_jobs, no_shows, cancellations, response_rate, on_time_rate, reliability_score, warning_count, is_suspended) VALUES
(1, 1, 4.85, 342, 1, 3, 96.00, 94.00, 92, 0, FALSE),
(2, 2, 4.90, 480, 0, 1, 98.00, 96.00, 97, 0, FALSE),
(3, 3, 4.70, 185, 2, 5, 92.00, 90.00, 86, 0, FALSE),
(4, 4, 4.92, 290, 0, 0, 99.00, 98.00, 98, 0, FALSE);

-- ----------------------------------------------------------------------------
-- 18. REPAIR & WARRANTY RECORDS (30-day Warranty Tracking)
-- ----------------------------------------------------------------------------
INSERT INTO repair_records (id, booking_id, customer_id, technician_id, device_category, device_model, problem_fixed, parts_replaced, total_amount, completed_at, warranty_valid_until, is_repeat_reported) VALUES
(1, 'BK-1002', 1, 2, 'Refrigerator', 'Samsung RT28 Frost Free', 'Defrost heater & bimetal sensor replacement', 'Samsung Sensor DA47-00243K & Heater Tube', 2199.00, DATE_SUB(CURDATE(), INTERVAL 12 DAY), DATE_ADD(DATE_SUB(CURDATE(), INTERVAL 12 DAY), INTERVAL 30 DAY), FALSE);

SET FOREIGN_KEY_CHECKS = 1;
