-- ============================================================================
-- FIXCONNECT - Enterprise Relational Database Schema v2 (database/schema_v2.sql)
-- Extends Core Schema with Audit Forensics, Dispute Mediation, Parts Inventory,
-- Dynamic Route Scheduling, 30-Day Warranties, and Trilingual Dispatch Logs.
-- Target RDBMS: MySQL 8.0+ / SQLite 3.35+ compatible.
-- STRICT ZERO EXTERNAL API DEPENDENCY.
-- ============================================================================

-- 1. Cryptographic Audit Trail & Security Forensics
CREATE TABLE IF NOT EXISTS audit_events (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    event_id VARCHAR(64) NOT NULL UNIQUE,
    timestamp DATETIME NOT NULL,
    user_id INT NULL,
    user_email VARCHAR(120) NULL,
    user_role VARCHAR(32) NULL,
    action VARCHAR(64) NOT NULL,
    category VARCHAR(64) NOT NULL,
    resource_type VARCHAR(64) NOT NULL,
    resource_id VARCHAR(64) NULL,
    details_json TEXT NULL,
    ip_address VARCHAR(45) DEFAULT '127.0.0.1',
    severity VARCHAR(32) DEFAULT 'INFO',
    prev_hash VARCHAR(64) NOT NULL,
    record_hash VARCHAR(64) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_audit_timestamp (timestamp),
    INDEX idx_audit_user (user_id),
    INDEX idx_audit_action (action),
    INDEX idx_audit_category (category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Dispute Resolution & Arbitration Records
CREATE TABLE IF NOT EXISTS disputes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    dispute_id VARCHAR(32) NOT NULL UNIQUE,
    booking_id VARCHAR(32) NOT NULL,
    customer_id INT NOT NULL,
    technician_id INT NULL,
    dispute_type VARCHAR(64) NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    claimed_amount DECIMAL(10, 2) DEFAULT 0.00,
    severity VARCHAR(32) DEFAULT 'MEDIUM',
    status VARCHAR(32) DEFAULT 'FILED',
    sla_deadline DATETIME NOT NULL,
    arbitrator_id INT NULL,
    settlement_decision VARCHAR(64) NULL,
    refund_customer_amount DECIMAL(10, 2) DEFAULT 0.00,
    technician_penalty_points INT DEFAULT 0,
    arbitration_notes TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_dispute_booking (booking_id),
    INDEX idx_dispute_customer (customer_id),
    INDEX idx_dispute_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Dispute Evidence Chain
CREATE TABLE IF NOT EXISTS dispute_evidence (
    id INT AUTO_INCREMENT PRIMARY KEY,
    dispute_id VARCHAR(32) NOT NULL,
    uploader_role VARCHAR(32) NOT NULL,
    uploader_id INT NOT NULL,
    evidence_type VARCHAR(32) NOT NULL,
    title VARCHAR(255) NOT NULL,
    uri VARCHAR(512) NOT NULL,
    notes TEXT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_evidence_dispute (dispute_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Dispute Mediation Chat Log
CREATE TABLE IF NOT EXISTS dispute_messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    dispute_id VARCHAR(32) NOT NULL,
    sender_role VARCHAR(32) NOT NULL,
    sender_id INT NOT NULL,
    sender_name VARCHAR(120) NOT NULL,
    message TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_dispute_msg (dispute_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Spare Parts Inventory & Regional Warehouses
CREATE TABLE IF NOT EXISTS spare_parts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    part_id VARCHAR(32) NOT NULL UNIQUE,
    sku VARCHAR(64) NOT NULL UNIQUE,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(64) NOT NULL,
    base_price DECIMAL(10, 2) NOT NULL,
    gst_percent DECIMAL(5, 2) DEFAULT 18.00,
    warranty_days INT DEFAULT 90,
    stock_quantity INT DEFAULT 0,
    is_oem_certified BOOLEAN DEFAULT TRUE,
    description TEXT NULL,
    warehouse_location VARCHAR(120) DEFAULT 'Vijayawada Central Logistics Hub',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_part_category (category),
    INDEX idx_part_sku (sku)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Spare Parts Model Compatibility Matrix
CREATE TABLE IF NOT EXISTS part_compatibilities (
    id INT AUTO_INCREMENT PRIMARY KEY,
    part_id VARCHAR(32) NOT NULL,
    brand_name VARCHAR(64) NOT NULL,
    model_pattern VARCHAR(120) NOT NULL,
    is_verified BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_compat_part (part_id),
    INDEX idx_compat_brand (brand_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Appointment Scheduling & Slot Windows
CREATE TABLE IF NOT EXISTS service_slots (
    id INT AUTO_INCREMENT PRIMARY KEY,
    slot_id VARCHAR(32) NOT NULL,
    technician_id INT NOT NULL,
    slot_date DATE NOT NULL,
    time_window VARCHAR(64) NOT NULL,
    booking_id VARCHAR(32) NULL,
    locality VARCHAR(120) DEFAULT 'Benz Circle',
    is_booked BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_tech_slot (technician_id, slot_date, slot_id),
    INDEX idx_slot_date (slot_date),
    INDEX idx_slot_booking (booking_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. 30-Day Post-Service Warranty Claims
CREATE TABLE IF NOT EXISTS warranty_claims (
    id INT AUTO_INCREMENT PRIMARY KEY,
    claim_id VARCHAR(32) NOT NULL UNIQUE,
    original_booking_id VARCHAR(32) NOT NULL,
    customer_id INT NOT NULL,
    technician_id INT NOT NULL,
    symptom VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    days_since_completion INT NOT NULL,
    revisit_booking_id VARCHAR(32) NOT NULL UNIQUE,
    status VARCHAR(32) DEFAULT 'APPROVED_ZERO_FEE',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_war_orig_booking (original_booking_id),
    INDEX idx_war_cust (customer_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. Multilingual Notification Logs
CREATE TABLE IF NOT EXISTS notification_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    notif_id VARCHAR(32) NOT NULL UNIQUE,
    user_id INT NOT NULL,
    channel VARCHAR(32) NOT NULL,
    language VARCHAR(8) DEFAULT 'en',
    template_key VARCHAR(64) NOT NULL,
    message TEXT NOT NULL,
    status VARCHAR(32) DEFAULT 'DELIVERED',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_notif_user (user_id),
    INDEX idx_notif_template (template_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
