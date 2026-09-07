-- ============================================================================
-- FIXCONNECT - Phase 2 MySQL Relational Database Schema
-- Production-Ready, Fully Normalized, Zero External API Dependency
-- Storage Engine: InnoDB, Character Set: utf8mb4, Collation: utf8mb4_unicode_ci
-- ============================================================================

CREATE DATABASE IF NOT EXISTS fixconnect_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE fixconnect_db;

-- Disable foreign key checks during schema creation
SET FOREIGN_KEY_CHECKS = 0;

-- ----------------------------------------------------------------------------
-- 1. USERS & ROLES
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS users;
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(191) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('CUSTOMER', 'TECHNICIAN', 'ADMIN') NOT NULL DEFAULT 'CUSTOMER',
    phone VARCHAR(20) NOT NULL UNIQUE,
    status ENUM('ACTIVE', 'SUSPENDED', 'BLOCKED') NOT NULL DEFAULT 'ACTIVE',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_users_role (role),
    INDEX idx_users_status (status)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 2. CUSTOMERS
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS customers;
CREATE TABLE customers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    address TEXT NOT NULL,
    area VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL DEFAULT 'Vijayawada',
    district VARCHAR(100) NOT NULL DEFAULT 'Krishna',
    state VARCHAR(100) NOT NULL DEFAULT 'Andhra Pradesh',
    pincode VARCHAR(10) NOT NULL,
    latitude DECIMAL(10, 8) NOT NULL DEFAULT 16.5062,
    longitude DECIMAL(11, 8) NOT NULL DEFAULT 80.6480,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_customers_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    INDEX idx_customers_pincode (pincode),
    INDEX idx_customers_city (city)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 3. TECHNICIANS
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS technicians;
CREATE TABLE technicians (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    specialty VARCHAR(150) NOT NULL DEFAULT 'Electronics Specialist',
    experience_years INT NOT NULL DEFAULT 1,
    rating DECIMAL(3, 2) NOT NULL DEFAULT 5.00,
    reviews_count INT NOT NULL DEFAULT 0,
    completed_jobs INT NOT NULL DEFAULT 0,
    response_rate DECIMAL(5, 2) NOT NULL DEFAULT 100.00,
    on_time_rate DECIMAL(5, 2) NOT NULL DEFAULT 100.00,
    no_shows INT NOT NULL DEFAULT 0,
    reliability_score INT NOT NULL DEFAULT 95,
    inspection_fee DECIMAL(10, 2) NOT NULL DEFAULT 199.00,
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    availability ENUM('AVAILABLE', 'BUSY', 'OFFLINE') NOT NULL DEFAULT 'AVAILABLE',
    status ENUM('ACTIVE', 'UNDER_REVIEW', 'SUSPENDED', 'BLOCKED') NOT NULL DEFAULT 'ACTIVE',
    base_area VARCHAR(100) NOT NULL DEFAULT 'Governorpet',
    city VARCHAR(100) NOT NULL DEFAULT 'Vijayawada',
    latitude DECIMAL(10, 8) NOT NULL DEFAULT 16.5135,
    longitude DECIMAL(11, 8) NOT NULL DEFAULT 80.6275,
    avatar_url VARCHAR(255),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_technicians_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    INDEX idx_technicians_status (status),
    INDEX idx_technicians_availability (availability),
    INDEX idx_technicians_rating (rating),
    INDEX idx_technicians_reliability (reliability_score)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 4. ADMINS
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS admins;
CREATE TABLE admins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    designation VARCHAR(100) NOT NULL DEFAULT 'Platform Administrator',
    permissions_level ENUM('SUPER_ADMIN', 'OPERATIONS', 'SUPPORT') NOT NULL DEFAULT 'OPERATIONS',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_admins_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 5. TECHNICIAN VERIFICATION RECORDS
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS technician_verifications;
CREATE TABLE technician_verifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    technician_id INT NOT NULL,
    id_type ENUM('AADHAAR', 'PAN', 'VOTER_ID', 'DRIVING_LICENSE') NOT NULL,
    id_number VARCHAR(100) NOT NULL,
    document_path VARCHAR(255),
    certificate_path VARCHAR(255),
    status ENUM('PENDING', 'VERIFIED', 'REJECTED') NOT NULL DEFAULT 'PENDING',
    rejection_reason TEXT,
    verified_by INT,
    verified_at DATETIME,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_tech_verification_tech FOREIGN KEY (technician_id) REFERENCES technicians (id) ON DELETE CASCADE,
    CONSTRAINT fk_tech_verification_admin FOREIGN KEY (verified_by) REFERENCES admins (id) ON DELETE SET NULL,
    INDEX idx_verification_status (status)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 6. SKILLS & TECHNICIAN SKILLS
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS skills;
CREATE TABLE skills (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    category VARCHAR(100) NOT NULL,
    description TEXT
) ENGINE=InnoDB;

DROP TABLE IF EXISTS technician_skills;
CREATE TABLE technician_skills (
    technician_id INT NOT NULL,
    skill_id INT NOT NULL,
    PRIMARY KEY (technician_id, skill_id),
    CONSTRAINT fk_ts_tech FOREIGN KEY (technician_id) REFERENCES technicians (id) ON DELETE CASCADE,
    CONSTRAINT fk_ts_skill FOREIGN KEY (skill_id) REFERENCES skills (id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 7. DEVICE CATEGORIES & DEVICES
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS device_categories;
CREATE TABLE device_categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    slug VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    icon VARCHAR(50) NOT NULL DEFAULT 'bi-gear',
    description TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

DROP TABLE IF EXISTS devices;
CREATE TABLE devices (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category_id INT NOT NULL,
    brand VARCHAR(100) NOT NULL,
    model_name VARCHAR(100) NOT NULL,
    device_type VARCHAR(100),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_devices_category FOREIGN KEY (category_id) REFERENCES device_categories (id) ON DELETE CASCADE,
    INDEX idx_devices_category (category_id),
    INDEX idx_devices_brand (brand)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 8. PROBLEM TAXONOMY (For Rule-Based & Phase 3 AI Integration)
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS problem_categories;
CREATE TABLE problem_categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    severity ENUM('LOW', 'MEDIUM', 'HIGH', 'CRITICAL') NOT NULL DEFAULT 'MEDIUM',
    CONSTRAINT fk_pc_category FOREIGN KEY (category_id) REFERENCES device_categories (id) ON DELETE CASCADE
) ENGINE=InnoDB;

DROP TABLE IF EXISTS problems;
CREATE TABLE problems (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category_id INT NOT NULL,
    symptom VARCHAR(255) NOT NULL,
    description TEXT,
    possible_causes TEXT NOT NULL,
    basic_checks TEXT NOT NULL,
    suggested_solution TEXT NOT NULL,
    severity ENUM('LOW', 'MEDIUM', 'HIGH', 'CRITICAL') NOT NULL DEFAULT 'MEDIUM',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_problems_category FOREIGN KEY (category_id) REFERENCES device_categories (id) ON DELETE CASCADE,
    INDEX idx_problems_symptom (symptom)
) ENGINE=InnoDB;

DROP TABLE IF EXISTS solutions;
CREATE TABLE solutions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    problem_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    diy_guide TEXT,
    estimated_parts_cost DECIMAL(10, 2) DEFAULT 0.00,
    estimated_labor_cost DECIMAL(10, 2) DEFAULT 0.00,
    requires_technician BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_solutions_problem FOREIGN KEY (problem_id) REFERENCES problems (id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 9. SERVICE AREAS
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS service_areas;
CREATE TABLE service_areas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    technician_id INT NOT NULL,
    area_name VARCHAR(100) NOT NULL,
    pincode VARCHAR(10) NOT NULL,
    city VARCHAR(100) NOT NULL DEFAULT 'Vijayawada',
    CONSTRAINT fk_sa_technician FOREIGN KEY (technician_id) REFERENCES technicians (id) ON DELETE CASCADE,
    INDEX idx_sa_pincode (pincode),
    INDEX idx_sa_area (area_name)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 10. BOOKINGS & WORKFLOW STATE MACHINE
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS bookings;
CREATE TABLE bookings (
    id VARCHAR(20) PRIMARY KEY, -- e.g. BK-1001
    customer_id INT NOT NULL,
    technician_id INT NOT NULL,
    device_category VARCHAR(100) NOT NULL,
    device_brand VARCHAR(100),
    device_model VARCHAR(100),
    problem_description TEXT NOT NULL,
    booking_date DATE NOT NULL,
    time_slot ENUM('MORNING', 'AFTERNOON', 'EVENING') NOT NULL,
    customer_address TEXT NOT NULL,
    customer_area VARCHAR(100) NOT NULL,
    customer_pincode VARCHAR(10) NOT NULL,
    customer_lat DECIMAL(10, 8) NOT NULL,
    customer_lon DECIMAL(11, 8) NOT NULL,
    booking_fee DECIMAL(10, 2) NOT NULL DEFAULT 0.00, -- STRICT RULE: 0.00
    status ENUM(
        'BOOKED',
        'ACCEPTED',
        'ON_THE_WAY',
        'ARRIVED',
        'INSPECTION_STARTED',
        'INSPECTION_COMPLETED',
        'ESTIMATE_GIVEN',
        'WAITING_FOR_APPROVAL',
        'REPAIR_APPROVED',
        'REPAIR_IN_PROGRESS',
        'COMPLETED',
        'CUSTOMER_DEFERRED',
        'REPAIR_DEFERRED',
        'CANCELLED'
    ) NOT NULL DEFAULT 'BOOKED',
    cancellation_reason TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_bookings_customer FOREIGN KEY (customer_id) REFERENCES customers (id) ON DELETE RESTRICT,
    CONSTRAINT fk_bookings_technician FOREIGN KEY (technician_id) REFERENCES technicians (id) ON DELETE RESTRICT,
    INDEX idx_bookings_status (status),
    INDEX idx_bookings_date_slot (technician_id, booking_date, time_slot)
) ENGINE=InnoDB;

DROP TABLE IF EXISTS booking_status_history;
CREATE TABLE booking_status_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id VARCHAR(20) NOT NULL,
    from_status VARCHAR(50),
    to_status VARCHAR(50) NOT NULL,
    changed_by_user_id INT,
    notes TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_bsh_booking FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE CASCADE,
    CONSTRAINT fk_bsh_user FOREIGN KEY (changed_by_user_id) REFERENCES users (id) ON DELETE SET NULL,
    INDEX idx_bsh_booking (booking_id)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 11. INSPECTIONS
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS inspections;
CREATE TABLE inspections (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id VARCHAR(20) NOT NULL UNIQUE,
    technician_id INT NOT NULL,
    diagnosed_problem TEXT NOT NULL,
    root_cause TEXT NOT NULL,
    required_parts TEXT,
    labor_details TEXT,
    inspection_fee DECIMAL(10, 2) NOT NULL DEFAULT 199.00, -- Doorstep Inspection Fee ₹199
    notes TEXT,
    inspection_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status ENUM('PENDING', 'COMPLETED') NOT NULL DEFAULT 'COMPLETED',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_inspections_booking FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE CASCADE,
    CONSTRAINT fk_inspections_tech FOREIGN KEY (technician_id) REFERENCES technicians (id) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 12. ESTIMATES & ESTIMATE ITEMS
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS estimates;
CREATE TABLE estimates (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id VARCHAR(20) NOT NULL UNIQUE,
    inspection_id INT NOT NULL,
    parts_cost DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    labor_cost DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    inspection_fee DECIMAL(10, 2) NOT NULL DEFAULT 199.00,
    total_amount DECIMAL(10, 2) NOT NULL,
    decision ENUM('PENDING', 'APPROVED', 'DEFERRED') NOT NULL DEFAULT 'PENDING',
    decision_notes TEXT,
    decision_at DATETIME,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_estimates_booking FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE CASCADE,
    CONSTRAINT fk_estimates_inspection FOREIGN KEY (inspection_id) REFERENCES inspections (id) ON DELETE CASCADE
) ENGINE=InnoDB;

DROP TABLE IF EXISTS estimate_items;
CREATE TABLE estimate_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    estimate_id INT NOT NULL,
    item_type ENUM('PART', 'LABOR', 'INSPECTION') NOT NULL,
    description VARCHAR(255) NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    unit_price DECIMAL(10, 2) NOT NULL,
    total_price DECIMAL(10, 2) NOT NULL,
    CONSTRAINT fk_ei_estimate FOREIGN KEY (estimate_id) REFERENCES estimates (id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 13. PAYMENTS (Internal Simulated Payments Only, ZERO External APIs)
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS payments;
CREATE TABLE payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id VARCHAR(20) NOT NULL,
    customer_id INT NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    payment_type ENUM('INSPECTION_ONLY', 'FULL_REPAIR') NOT NULL,
    payment_method ENUM('CASH', 'UPI_SIMULATION', 'CARD_SIMULATION') NOT NULL DEFAULT 'UPI_SIMULATION',
    payment_status ENUM('PENDING', 'COMPLETED', 'FAILED', 'REFUNDED') NOT NULL DEFAULT 'COMPLETED',
    transaction_id VARCHAR(50) NOT NULL UNIQUE, -- e.g. TXN-FC-98421
    receipt_data TEXT,
    paid_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_payments_booking FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE RESTRICT,
    CONSTRAINT fk_payments_customer FOREIGN KEY (customer_id) REFERENCES customers (id) ON DELETE RESTRICT,
    INDEX idx_payments_status (payment_status),
    INDEX idx_payments_tx (transaction_id)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 14. REVIEWS & RATINGS
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS reviews;
CREATE TABLE reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id VARCHAR(20) NOT NULL UNIQUE,
    customer_id INT NOT NULL,
    technician_id INT NOT NULL,
    rating INT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    service_quality INT NOT NULL CHECK (service_quality BETWEEN 1 AND 5),
    behavior INT NOT NULL CHECK (behavior BETWEEN 1 AND 5),
    timeliness INT NOT NULL CHECK (timeliness BETWEEN 1 AND 5),
    comment TEXT,
    technician_rating_of_customer INT CHECK (technician_rating_of_customer BETWEEN 1 AND 5),
    technician_comment TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_reviews_booking FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE CASCADE,
    CONSTRAINT fk_reviews_customer FOREIGN KEY (customer_id) REFERENCES customers (id) ON DELETE RESTRICT,
    CONSTRAINT fk_reviews_tech FOREIGN KEY (technician_id) REFERENCES technicians (id) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 15. COMPLAINTS & DISPUTES
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS complaints;
CREATE TABLE complaints (
    id VARCHAR(20) PRIMARY KEY, -- e.g. CMP-501
    booking_id VARCHAR(20) NOT NULL,
    customer_id INT NOT NULL,
    technician_id INT NOT NULL,
    category ENUM(
        'TECHNICIAN_NO_SHOW',
        'WRONG_ESTIMATE',
        'POOR_REPAIR',
        'FALSE_COMPLETION',
        'OVERCHARGING',
        'UNPROFESSIONAL_BEHAVIOR',
        'SAME_PROBLEM_RETURNED',
        'OTHER'
    ) NOT NULL,
    description TEXT NOT NULL,
    is_warranty_claim BOOLEAN NOT NULL DEFAULT FALSE,
    previous_repair_id INT,
    status ENUM('OPEN', 'INVESTIGATING', 'RESOLVED', 'ESCALATED') NOT NULL DEFAULT 'OPEN',
    resolution_notes TEXT,
    resolved_by INT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at DATETIME,
    CONSTRAINT fk_complaints_booking FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE RESTRICT,
    CONSTRAINT fk_complaints_customer FOREIGN KEY (customer_id) REFERENCES customers (id) ON DELETE RESTRICT,
    CONSTRAINT fk_complaints_tech FOREIGN KEY (technician_id) REFERENCES technicians (id) ON DELETE RESTRICT,
    CONSTRAINT fk_complaints_admin FOREIGN KEY (resolved_by) REFERENCES admins (id) ON DELETE SET NULL,
    INDEX idx_complaints_status (status),
    INDEX idx_complaints_category (category)
) ENGINE=InnoDB;

DROP TABLE IF EXISTS complaint_updates;
CREATE TABLE complaint_updates (
    id INT AUTO_INCREMENT PRIMARY KEY,
    complaint_id VARCHAR(20) NOT NULL,
    user_id INT NOT NULL,
    message TEXT NOT NULL,
    status_change VARCHAR(50),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_cu_complaint FOREIGN KEY (complaint_id) REFERENCES complaints (id) ON DELETE CASCADE,
    CONSTRAINT fk_cu_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 16. NOTIFICATIONS (Database-Driven, ZERO Firebase)
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS notifications;
CREATE TABLE notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    message TEXT NOT NULL,
    notification_type VARCHAR(50) NOT NULL DEFAULT 'GENERAL',
    link_url VARCHAR(255),
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notifications_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    INDEX idx_notifications_user_read (user_id, is_read)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 17. RELIABILITY, REPAIRS & WARRANTY RECORDS
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS reliability;
CREATE TABLE reliability (
    id INT AUTO_INCREMENT PRIMARY KEY,
    technician_id INT NOT NULL UNIQUE,
    rating DECIMAL(3, 2) NOT NULL DEFAULT 5.00,
    completed_jobs INT NOT NULL DEFAULT 0,
    no_shows INT NOT NULL DEFAULT 0,
    cancellations INT NOT NULL DEFAULT 0,
    response_rate DECIMAL(5, 2) NOT NULL DEFAULT 100.00,
    on_time_rate DECIMAL(5, 2) NOT NULL DEFAULT 100.00,
    reliability_score INT NOT NULL DEFAULT 95,
    warning_count INT NOT NULL DEFAULT 0,
    is_suspended BOOLEAN NOT NULL DEFAULT FALSE,
    last_evaluated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_rel_tech FOREIGN KEY (technician_id) REFERENCES technicians (id) ON DELETE CASCADE
) ENGINE=InnoDB;

DROP TABLE IF EXISTS repair_records;
CREATE TABLE repair_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id VARCHAR(20) NOT NULL UNIQUE,
    customer_id INT NOT NULL,
    technician_id INT NOT NULL,
    device_category VARCHAR(100) NOT NULL,
    device_model VARCHAR(100),
    problem_fixed TEXT NOT NULL,
    parts_replaced TEXT,
    total_amount DECIMAL(10, 2) NOT NULL,
    completed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    warranty_valid_until DATE NOT NULL, -- completed_at + 30 days
    is_repeat_reported BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT fk_rr_booking FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE RESTRICT,
    CONSTRAINT fk_rr_customer FOREIGN KEY (customer_id) REFERENCES customers (id) ON DELETE RESTRICT,
    CONSTRAINT fk_rr_tech FOREIGN KEY (technician_id) REFERENCES technicians (id) ON DELETE RESTRICT,
    INDEX idx_rr_customer_device (customer_id, device_category)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 18. AUDIT LOGS
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS activity_logs;
CREATE TABLE activity_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(50) NOT NULL,
    entity_id VARCHAR(50),
    details TEXT,
    ip_address VARCHAR(45),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_al_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE SET NULL
) ENGINE=InnoDB;

SET FOREIGN_KEY_CHECKS = 1;
