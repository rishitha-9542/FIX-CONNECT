-- ============================================================================
-- FIXCONNECT - Enterprise Relational DDL Specification v3
-- Production data architecture for multi-region operations across Andhra Pradesh.
-- Enforces relational integrity, audit traceability, and performance indexing.
-- Target RDBMS: MySQL 8.0+ / SQLite 3.35+
-- STRICT ZERO EXTERNAL API DEPENDENCIES.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Table: technician_skills_ledger
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS technician_skills_ledger (
id BIGINT AUTO_INCREMENT PRIMARY KEY,
    technician_id INT NOT NULL,
    category_id INT NOT NULL,
    skill_level VARCHAR(32) DEFAULT 'CERTIFIED' COMMENT 'TRAINEE, CERTIFIED, SENIOR_SPECIALIST, MASTER_ENGINEER',
    oem_certifications TEXT NULL COMMENT 'Comma-separated OEM brands e.g. Samsung, LG, Daikin, Voltas',
    years_experience DECIMAL(4,1) DEFAULT 3.0,
    theoretical_score DECIMAL(5,2) DEFAULT 88.50,
    practical_score DECIMAL(5,2) DEFAULT 92.00,
    certified_by VARCHAR(120) DEFAULT 'FixConnect Technical Standards Directorate',
    certified_at DATETIME NOT NULL,
    expires_at DATETIME NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_tech_skill (technician_id, category_id),
    INDEX idx_skill_level (skill_level)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Table: technician_attendance_logs
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS technician_attendance_logs (
id BIGINT AUTO_INCREMENT PRIMARY KEY,
    technician_id INT NOT NULL,
    duty_date DATE NOT NULL,
    clock_in_time DATETIME NOT NULL,
    clock_out_time DATETIME NULL,
    clock_in_locality VARCHAR(120) NOT NULL COMMENT 'Benz Circle, Governorpet, etc.',
    clock_in_latitude DECIMAL(10,8) NOT NULL,
    clock_in_longitude DECIMAL(11,8) NOT NULL,
    battery_level_percent INT DEFAULT 100,
    app_version VARCHAR(32) DEFAULT '2.4.0',
    total_hours_online DECIMAL(4,2) DEFAULT 0.00,
    jobs_accepted_count INT DEFAULT 0,
    jobs_declined_count INT DEFAULT 0,
    status VARCHAR(32) DEFAULT 'ON_DUTY',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_tech_duty (technician_id, duty_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Table: technician_payout_batches
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS technician_payout_batches (
id BIGINT AUTO_INCREMENT PRIMARY KEY,
    batch_reference VARCHAR(64) NOT NULL UNIQUE,
    technician_id INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    total_bookings_settled INT DEFAULT 0,
    gross_billings DECIMAL(12,2) NOT NULL,
    technician_share DECIMAL(12,2) NOT NULL,
    platform_commission DECIMAL(12,2) NOT NULL,
    tds_withheld_section_194o DECIMAL(10,2) NOT NULL,
    penalty_deductions DECIMAL(10,2) DEFAULT 0.00,
    incentive_bonuses DECIMAL(10,2) DEFAULT 0.00,
    net_disbursed_amount DECIMAL(12,2) NOT NULL,
    bank_account_masked VARCHAR(32) NOT NULL,
    bank_ifsc_code VARCHAR(16) NOT NULL,
    banking_utr_reference VARCHAR(64) NULL,
    payment_gateway VARCHAR(32) DEFAULT 'NEFT_IMPS_BANK_DIRECT',
    disbursed_at DATETIME NULL,
    status VARCHAR(32) DEFAULT 'INITIATED',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_payout_tech (technician_id),
    INDEX idx_payout_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Table: customer_address_book
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS customer_address_book (
id BIGINT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    address_tag VARCHAR(32) DEFAULT 'HOME' COMMENT 'HOME, OFFICE, PARENTAL, OTHER',
    is_default BOOLEAN DEFAULT FALSE,
    recipient_name VARCHAR(120) NOT NULL,
    contact_phone VARCHAR(32) NOT NULL,
    flat_villa_number VARCHAR(120) NOT NULL,
    building_apartment_name VARCHAR(255) NULL,
    street_landmark VARCHAR(255) NOT NULL,
    locality_area VARCHAR(120) NOT NULL,
    city VARCHAR(64) DEFAULT 'Vijayawada',
    district VARCHAR(64) DEFAULT 'Krishna',
    state VARCHAR(64) DEFAULT 'Andhra Pradesh',
    pincode VARCHAR(16) NOT NULL,
    latitude DECIMAL(10,8) NOT NULL,
    longitude DECIMAL(11,8) NOT NULL,
    gate_security_code VARCHAR(32) NULL,
    delivery_instructions TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_cust_addr (customer_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Table: appliance_service_history
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS appliance_service_history (
id BIGINT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    appliance_category VARCHAR(64) NOT NULL,
    brand_name VARCHAR(64) NOT NULL,
    model_number VARCHAR(120) NULL,
    serial_number VARCHAR(120) NULL,
    purchase_year INT NULL,
    last_service_booking_id VARCHAR(32) NULL,
    last_service_date DATE NOT NULL,
    total_service_count INT DEFAULT 1,
    cumulative_repair_spend DECIMAL(10,2) DEFAULT 0.00,
    active_warranty_until DATE NULL,
    health_status VARCHAR(32) DEFAULT 'HEALTHY',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_app_cust (customer_id),
    INDEX idx_app_cat (appliance_category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Table: spare_part_suppliers
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS spare_part_suppliers (
id INT AUTO_INCREMENT PRIMARY KEY,
    supplier_code VARCHAR(32) NOT NULL UNIQUE,
    company_name VARCHAR(255) NOT NULL,
    gstin VARCHAR(32) NOT NULL UNIQUE,
    contact_person VARCHAR(120) NOT NULL,
    phone VARCHAR(32) NOT NULL,
    email VARCHAR(120) NOT NULL,
    warehouse_address TEXT NOT NULL,
    city VARCHAR(64) DEFAULT 'Vijayawada',
    state VARCHAR(64) DEFAULT 'Andhra Pradesh',
    pincode VARCHAR(16) NOT NULL,
    is_authorized_distributor BOOLEAN DEFAULT TRUE,
    rating DECIMAL(3,2) DEFAULT 4.80,
    credit_period_days INT DEFAULT 30,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Table: purchase_orders
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS purchase_orders (
id BIGINT AUTO_INCREMENT PRIMARY KEY,
    po_number VARCHAR(64) NOT NULL UNIQUE,
    supplier_id INT NOT NULL,
    order_date DATE NOT NULL,
    expected_delivery_date DATE NOT NULL,
    delivery_hub VARCHAR(120) DEFAULT 'Vijayawada Central Logistics Depot',
    subtotal_amount DECIMAL(12,2) NOT NULL,
    gst_amount DECIMAL(10,2) NOT NULL,
    total_amount DECIMAL(12,2) NOT NULL,
    payment_terms VARCHAR(64) DEFAULT 'NET_30_DAYS',
    status VARCHAR(32) DEFAULT 'ORDERED',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_po_supplier (supplier_id),
    INDEX idx_po_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Table: warehouse_inventory_ledger
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS warehouse_inventory_ledger (
id BIGINT AUTO_INCREMENT PRIMARY KEY,
    part_id VARCHAR(32) NOT NULL,
    warehouse_code VARCHAR(32) DEFAULT 'VJA-CENTRAL-01',
    transaction_type VARCHAR(32) NOT NULL COMMENT 'STOCK_RECEIPT, DISPATCH_TO_PRO, RETURN_TO_STOCK, SCRAP_WRITE_OFF',
    quantity INT NOT NULL,
    balance_quantity_after INT NOT NULL,
    unit_cost_price DECIMAL(10,2) NOT NULL,
    reference_order_id VARCHAR(64) NULL,
    authorized_by_admin_id INT NOT NULL,
    notes TEXT NULL,
    timestamp DATETIME NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_inv_part (part_id),
    INDEX idx_inv_type (transaction_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Table: dispute_arbitration_hearings
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dispute_arbitration_hearings (
id BIGINT AUTO_INCREMENT PRIMARY KEY,
    hearing_reference VARCHAR(64) NOT NULL UNIQUE,
    dispute_id VARCHAR(32) NOT NULL,
    arbitrator_admin_id INT NOT NULL,
    scheduled_time DATETIME NOT NULL,
    customer_joined_at DATETIME NULL,
    technician_joined_at DATETIME NULL,
    hearing_mode VARCHAR(32) DEFAULT 'INTERNAL_TELECONFERENCE_AND_LOGS',
    arbitrator_ruling_type VARCHAR(64) NOT NULL,
    remedy_assigned VARCHAR(64) NOT NULL,
    penalty_points_imposed INT DEFAULT 0,
    customer_compensation_inr DECIMAL(10,2) DEFAULT 0.00,
    hearing_minutes_notes TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_hearing_dispute (dispute_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Table: customer_loyalty_credits
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS customer_loyalty_credits (
id BIGINT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    credit_reference VARCHAR(64) NOT NULL UNIQUE,
    credit_reason VARCHAR(64) NOT NULL COMMENT 'LATE_ARRIVAL_COMPENSATION, FIRST_VISIT_PROMO, REFERRAL_BONUS, COURTESY_CREDIT',
    credit_amount DECIMAL(8,2) NOT NULL,
    available_balance DECIMAL(8,2) NOT NULL,
    issued_at DATETIME NOT NULL,
    expires_at DATETIME NOT NULL,
    is_redeemed BOOLEAN DEFAULT FALSE,
    redeemed_booking_id VARCHAR(32) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_loyalty_cust (customer_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Table: sla_escalation_matrix
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sla_escalation_matrix (
id INT AUTO_INCREMENT PRIMARY KEY,
    escalation_tier VARCHAR(32) NOT NULL COMMENT 'TIER_1_DISPATCHER, TIER_2_OPERATIONS_MANAGER, TIER_3_EXECUTIVE_DIRECTOR',
    delay_threshold_minutes INT NOT NULL,
    target_event VARCHAR(64) NOT NULL,
    automated_action VARCHAR(120) NOT NULL,
    notification_recipients TEXT NOT NULL,
    sla_grace_period_minutes INT DEFAULT 5,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Table: system_health_heartbeats
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS system_health_heartbeats (
id BIGINT AUTO_INCREMENT PRIMARY KEY,
    node_identifier VARCHAR(64) NOT NULL DEFAULT 'VJA-CLUSTER-APP-01',
    environment VARCHAR(32) DEFAULT 'PRODUCTION',
    db_connection_latency_ms DECIMAL(6,2) NOT NULL,
    cache_status VARCHAR(32) DEFAULT 'ONLINE',
    pending_dispatch_jobs_count INT DEFAULT 0,
    active_technicians_online INT DEFAULT 0,
    avg_api_response_ms DECIMAL(6,2) DEFAULT 45.20,
    system_load_factor DECIMAL(4,2) DEFAULT 0.35,
    captured_at DATETIME NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_health_time (captured_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

