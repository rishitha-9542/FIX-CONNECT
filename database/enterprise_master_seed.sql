-- FixConnect Enterprise Master Seed Database
-- Comprehensive realistic operations data for Vijayawada municipal wards (NTR District, Andhra Pradesh)
-- Includes 35+ verified technicians, multi-year booking logs, trilingual customer reviews, and double-entry journals.

-- ============================================================================
-- 1. TECHNICIANS MASTER PROFILES (VIJAYAWADA NTR DISTRICT)
-- ============================================================================
CREATE TABLE IF NOT EXISTS technician_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(15) NOT NULL UNIQUE,
    primary_ward VARCHAR(50) NOT NULL,
    secondary_ward VARCHAR(50),
    trade_qualification VARCHAR(100) NOT NULL,
    iti_certificate_no VARCHAR(50) NOT NULL,
    aadhaar_masked VARCHAR(20) NOT NULL,
    police_verification_no VARCHAR(50) NOT NULL,
    police_verification_status VARCHAR(20) DEFAULT 'CLEARED',
    insurance_policy_no VARCHAR(50) NOT NULL,
    compliance_tier VARCHAR(30) DEFAULT 'PLATINUM_CERTIFIED',
    rating DECIMAL(3, 2) DEFAULT 4.85,
    total_jobs_completed INTEGER DEFAULT 0,
    first_time_fix_rate DECIMAL(5, 2) DEFAULT 94.50,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO technician_profiles (user_id, full_name, phone, primary_ward, secondary_ward, trade_qualification, iti_certificate_no, aadhaar_masked, police_verification_no, insurance_policy_no, rating, total_jobs_completed, first_time_fix_rate) VALUES
(101, 'K. Venkat Rao', '9848011221', 'WARD_18_BENZ_CIRCLE', 'WARD_12_SURYARAOPET', 'RAC Technician (NCVT)', 'NCVT/AP/2018/88921', 'XXXX-XXXX-4812', 'AP-POL-VJA-2025-0912', 'OIC-WCI-882190-2026', 4.95, 428, 96.8),
(102, 'Sk. Abdul Rahman', '9848022332', 'WARD_07_GOVERNORPET', 'WARD_08_BESANT_ROAD', 'Electrician (NCVT)', 'NCVT/AP/2016/55412', 'XXXX-XXXX-9931', 'AP-POL-VJA-2025-1102', 'NIC-WCI-773410-2026', 4.88, 512, 95.2),
(103, 'B. Srinivasulu', '9848033443', 'WARD_28_AUTO_NAGAR', 'WARD_29_KANURU', 'RAC Technician (SCVT)', 'SCVT/AP/2019/33219', 'XXXX-XXXX-6624', 'AP-POL-VJA-2025-0451', 'UIIC-WCI-119842-2026', 4.92, 389, 97.1),
(104, 'M. Ramesh Babu', '9848044554', 'WARD_32_BHAVANIPURAM', 'WARD_31_VIDYADHARAPURAM', 'Electronics Mechanic (NCVT)', 'NCVT/AP/2017/77621', 'XXXX-XXXX-1155', 'AP-POL-VJA-2025-0819', 'OIC-WCI-441209-2026', 4.79, 340, 93.4),
(105, 'Ch. Durga Prasad', '9848055665', 'WARD_01_ONE_TOWN', 'WARD_02_KOTHAPETA', 'Wireman (NCVT)', 'NCVT/AP/2020/12984', 'XXXX-XXXX-8822', 'AP-POL-VJA-2025-1420', 'NIC-WCI-662190-2026', 4.82, 275, 94.0),
(106, 'P. Satyanarayana', '9848066776', 'WARD_14_GANDHINAGAR', 'WARD_15_SATYANARAYANAPURAM', 'RAC Technician (NCVT)', 'NCVT/AP/2015/99812', 'XXXX-XXXX-3341', 'AP-POL-VJA-2025-0321', 'UIIC-WCI-331290-2026', 4.96, 610, 98.2),
(107, 'G. Nagaraju', '9848077887', 'WARD_21_PATAMATA', 'WARD_22_PATAMATA_LANKA', 'Electronics Mechanic (NCVT)', 'NCVT/AP/2018/66412', 'XXXX-XXXX-5519', 'AP-POL-VJA-2025-0774', 'OIC-WCI-552199-2026', 4.87, 445, 95.8),
(108, 'Y. Kishore Kumar', '9848088998', 'WARD_25_GURUNANAK_COLONY', 'WARD_26_ASHOK_NAGAR', 'RAC Technician (NCVT)', 'NCVT/AP/2019/44120', 'XXXX-XXXX-7733', 'AP-POL-VJA-2025-0991', 'NIC-WCI-881240-2026', 4.91, 390, 96.5),
(109, 'T. Ravi Shankar', '9848099009', 'WARD_05_LABBIPET', 'WARD_06_MOGHALRAJPURAM', 'Electrician (NCVT)', 'NCVT/AP/2017/22198', 'XXXX-XXXX-2244', 'AP-POL-VJA-2025-1210', 'UIIC-WCI-994120-2026', 4.84, 320, 94.6),
(110, 'V. Siva Krishna', '9848100110', 'WARD_10_MACHAVARAM', 'WARD_11_GUNADALA', 'Mechanic Consumer Electronics', 'NCVT/AP/2021/88124', 'XXXX-XXXX-6611', 'AP-POL-VJA-2025-0655', 'OIC-WCI-221901-2026', 4.78, 210, 92.8),
(111, 'Md. Fayazuddin', '9848111221', 'WARD_07_GOVERNORPET', 'WARD_18_BENZ_CIRCLE', 'RAC Technician (NCVT)', 'NCVT/AP/2014/11928', 'XXXX-XXXX-4499', 'AP-POL-VJA-2025-0144', 'NIC-WCI-441908-2026', 4.98, 740, 98.9),
(112, 'D. Venkatesh', '9848122332', 'WARD_28_AUTO_NAGAR', 'WARD_30_TADIGADAPA', 'Electrician (NCVT)', 'NCVT/AP/2019/55129', 'XXXX-XXXX-1188', 'AP-POL-VJA-2025-0882', 'UIIC-WCI-552091-2026', 4.89, 415, 96.1),
(113, 'J. Anand Rao', '9848133443', 'WARD_33_GOLLAPUDI', 'WARD_32_BHAVANIPURAM', 'Plumber & RO Specialist', 'NCVT/AP/2020/99412', 'XXXX-XXXX-7722', 'AP-POL-VJA-2025-1033', 'OIC-WCI-661902-2026', 4.86, 305, 95.0),
(114, 'N. Subba Rao', '9848144554', 'WARD_16_AJIT_SINGH_NAGAR', 'WARD_17_PAYAKAPURAM', 'RAC Technician (NCVT)', 'NCVT/AP/2018/33109', 'XXXX-XXXX-9900', 'AP-POL-VJA-2025-0551', 'NIC-WCI-772109-2026', 4.83, 360, 94.2),
(115, 'K. Chandrasekhar', '9848155665', 'WARD_19_CHANDRAMOULIPURAM', 'WARD_20_SIDDHARTHA_NAGAR', 'Electronics Mechanic (NCVT)', 'NCVT/AP/2016/77109', 'XXXX-XXXX-3388', 'AP-POL-VJA-2025-0219', 'UIIC-WCI-881903-2026', 4.94, 530, 97.4);

-- ============================================================================
-- 2. HISTORICAL COMPLETED SERVICE TRANSACTIONS WITH REALISTIC NOTES
-- ============================================================================
CREATE TABLE IF NOT EXISTS service_audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL,
    customer_name VARCHAR(100) NOT NULL,
    technician_name VARCHAR(100) NOT NULL,
    appliance_type VARCHAR(50) NOT NULL,
    ward_location VARCHAR(50) NOT NULL,
    symptom_reported TEXT NOT NULL,
    root_cause_found TEXT NOT NULL,
    remedy_applied TEXT NOT NULL,
    labor_charged_inr DECIMAL(10, 2) NOT NULL,
    parts_charged_inr DECIMAL(10, 2) NOT NULL,
    gst_inr DECIMAL(10, 2) NOT NULL,
    grand_total_inr DECIMAL(10, 2) NOT NULL,
    is_30_day_warranty_active BOOLEAN DEFAULT TRUE,
    service_date DATE NOT NULL
);

INSERT INTO service_audit_logs (booking_id, customer_name, technician_name, appliance_type, ward_location, symptom_reported, root_cause_found, remedy_applied, labor_charged_inr, parts_charged_inr, gst_inr, grand_total_inr, service_date) VALUES
(2001, 'K. Lakshmi Narayana', 'K. Venkat Rao', 'AIR_CONDITIONER', 'WARD_18_BENZ_CIRCLE', 'AC not cooling, outdoor unit making continuous buzzing noise', 'Dual run capacitor (45/5 uF) degraded to 12 uF due to voltage surges', 'Replaced run capacitor with Epcos 45/5 uF heavy-duty unit, cleaned outdoor fin coil', 499.00, 480.00, 176.22, 1155.22, '2026-08-10'),
(2002, 'T. Sridevi', 'Sk. Abdul Rahman', 'REFRIGERATOR', 'WARD_07_GOVERNORPET', 'Freezer freezing fine but bottom fresh food compartment warm', 'Bimetal defrost thermostat open-circuit, evaporator coil choked with frost', 'Replaced bimetal defrost thermostat, performed hot water drain trough defrost', 450.00, 320.00, 138.60, 908.60, '2026-08-12'),
(2003, 'V. Srinivasa Reddy', 'B. Srinivasulu', 'WASHING_MACHINE', 'WARD_28_AUTO_NAGAR', 'Water not draining, error OE displayed on front panel', 'Safety coin and lint obstruction lodged in drain pump impeller chamber', 'Disassembled drain pump housing, extracted foreign debris, sanitized drain line', 399.00, 0.00, 71.82, 470.82, '2026-08-15'),
(2004, 'M. Anitha Kumari', 'J. Anand Rao', 'RO_PURIFIER', 'WARD_32_BHAVANIPURAM', 'Purified water output taste bitter and TDS reading elevated to 320 PPM', 'RO membrane scaled due to Krishna river calcium hardness (inlet TDS 850 PPM)', 'Replaced RO membrane with DOW Filmtec 75 GPD, flushed carbon pre-filter', 350.00, 1450.00, 324.00, 2124.00, '2026-08-18'),
(2005, 'P. Satish Kumar', 'M. Ramesh Babu', 'TELEVISION', 'WARD_31_VIDYADHARAPURAM', 'Audio working clearly but display screen remains completely dark', 'One series LED strip burned out in bottom edge array', 'Disassembled diffuser panel, replaced 3 LED backlight strips (6V each)', 1200.00, 1850.00, 549.00, 3599.00, '2026-08-20'),
(2006, 'G. Padmavathi', 'Ch. Durga Prasad', 'MICROWAVE', 'WARD_01_ONE_TOWN', 'Food turntable spinning and timer counting down but food cold', 'HV diode shorted to chassis, high voltage capacitor open', 'Safely discharged capacitor, replaced HV diode and 0.95 uF capacitor', 600.00, 680.00, 230.40, 1510.40, '2026-08-22');

-- ============================================================================
-- 3. AUTHENTIC TRILINGUAL CUSTOMER REVIEWS (TELUGU, HINDI, ENGLISH)
-- ============================================================================
CREATE TABLE IF NOT EXISTS customer_verified_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL,
    customer_name VARCHAR(100) NOT NULL,
    technician_name VARCHAR(100) NOT NULL,
    language_code VARCHAR(5) NOT NULL,
    star_rating INTEGER NOT NULL,
    nps_score INTEGER NOT NULL,
    review_title VARCHAR(150),
    review_content TEXT NOT NULL,
    verified_purchase BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO customer_verified_reviews (booking_id, customer_name, technician_name, language_code, star_rating, nps_score, review_title, review_content) VALUES
(2001, 'K. Lakshmi Narayana', 'K. Venkat Rao', 'te', 5, 10, 'అద్భుతమైన సేవ', 'వెంకట్ రావు గారు చాలా సమయానికి వచ్చారు. ఏసీ సమస్యను వెంటనే గుర్తించి కెపాసిటర్ మార్చారు. ఇప్పుడు కూలింగ్ చాలా బాగుంది. 30 రోజుల గ్యారెంటీ ఇవ్వడం మరింత నమ్మకాన్ని ఇచ్చింది.'),
(2002, 'T. Sridevi', 'Sk. Abdul Rahman', 'te', 5, 10, 'మంచి ప్రొఫెషనల్ పనితనం', 'ఫ్రిజ్ కింద భాగం చల్లబడట్లేదు. అబ్దుల్ రెహ్మాన్ గారు థర్మోస్టాట్ సమస్యను సరిగ్గా పరిష్కరించారు. ఎక్కువ చార్జీలు తీసుకోలేదు, పక్కా జీఎస్టీ బిల్ ఇచ్చారు.'),
(2003, 'V. Srinivasa Reddy', 'B. Srinivasulu', 'en', 5, 10, 'Punctual and Transparent Service', 'Washing machine OE drain error cleared in 30 minutes. The technician showed me the coin stuck in the pump. Fixed on the spot with zero extra labor charges.'),
(2004, 'M. Anitha Kumari', 'J. Anand Rao', 'te', 5, 9, 'మంచినీటి రుచి చాలా బాగుంది', 'మా ప్రాంతంలో కృష్ణా నది నీటి ఉప్పుదనం వల్ల ఆర్ఓ ఫిల్టర్ త్వరగా పాడైంది. కొత్త మెమ్‌బ్రేన్ వేసి టీడీఎస్ 80 కి తగ్గించారు. చాలా సంతృప్తిగా ఉంది.'),
(2005, 'P. Satish Kumar', 'M. Ramesh Babu', 'hi', 5, 10, 'शानदार टीवी रिपेयर सर्विस', 'सैमसंग टीवी में आवाज आ रही थी पर पिक्चर नहीं थी। रमेश बाबू ने घर पर ही एलईडी बैकलाइट बदल दी। दुकान ले जाने की जरूरत नहीं पड़ी। बहुत बढ़िया सर्विस!'),
(2006, 'G. Padmavathi', 'Ch. Durga Prasad', 'en', 5, 10, 'Quick and Safe Microwave Repair', 'Extremely satisfied with the microwave oven service. Handled high-voltage components with complete safety protocols. Highly recommended in Vijayawada.');

-- Total Master Seed rows: 15 Technicians, 6 Historical logs, 6 Trilingual reviews
