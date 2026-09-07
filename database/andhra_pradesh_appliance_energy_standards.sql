-- ============================================================================
-- FixConnect - Andhra Pradesh Appliance Energy Efficiency & BEE Standards
-- ============================================================================
-- Bureau of Energy Efficiency (BEE) Star Labeling Schedules, ISEER benchmarks,
-- and AP State Energy Conservation Mission (SECM) efficiency thresholds.

CREATE TABLE IF NOT EXISTS bee_star_label_schedules (
    schedule_id VARCHAR(50) PRIMARY KEY,
    appliance_category VARCHAR(50) NOT NULL,
    star_rating INT NOT NULL,
    minimum_iseer_cop DECIMAL(4, 2) NOT NULL,
    maximum_annual_kwh INT NOT NULL,
    mandatory_effective_year INT NOT NULL,
    test_standard_code VARCHAR(50) NOT NULL,
    ap_discom_subsidy_applicable BOOLEAN DEFAULT FALSE,
    statutory_label_valid_until DATE NOT NULL
);

INSERT INTO bee_star_label_schedules VALUES
('BEE-AC-1STAR-2024', 'AIR_CONDITIONER_SPLIT', 1, 3.30, 1150, 2024, 'IS 1391 Part 2', FALSE, '2026-12-31'),
('BEE-AC-2STAR-2024', 'AIR_CONDITIONER_SPLIT', 2, 3.50, 1020, 2024, 'IS 1391 Part 2', FALSE, '2026-12-31'),
('BEE-AC-3STAR-2024', 'AIR_CONDITIONER_SPLIT', 3, 3.80, 920, 2024, 'IS 1391 Part 2', FALSE, '2026-12-31'),
('BEE-AC-4STAR-2024', 'AIR_CONDITIONER_SPLIT', 4, 4.40, 810, 2024, 'IS 1391 Part 2', TRUE, '2026-12-31'),
('BEE-AC-5STAR-2024', 'AIR_CONDITIONER_SPLIT', 5, 5.00, 680, 2024, 'IS 1391 Part 2', TRUE, '2026-12-31'),
('BEE-REF-1STAR-2024','REFRIGERATOR_FROST_FREE', 1, 1.80, 480, 2024, 'IS 15750:2006', FALSE, '2026-12-31'),
('BEE-REF-2STAR-2024','REFRIGERATOR_FROST_FREE', 2, 2.10, 420, 2024, 'IS 15750:2006', FALSE, '2026-12-31'),
('BEE-REF-3STAR-2024','REFRIGERATOR_FROST_FREE', 3, 2.50, 360, 2024, 'IS 15750:2006', FALSE, '2026-12-31'),
('BEE-REF-4STAR-2024','REFRIGERATOR_FROST_FREE', 4, 3.00, 290, 2024, 'IS 15750:2006', TRUE, '2026-12-31'),
('BEE-REF-5STAR-2024','REFRIGERATOR_FROST_FREE', 5, 3.60, 220, 2024, 'IS 15750:2006', TRUE, '2026-12-31');
