-- ============================================================================
-- FixConnect - APCPDCL Distribution Transformer Core Loss Ratings
-- ============================================================================
-- Bureau of Energy Efficiency Level-2 & Level-3 Energy Efficient Transformers
-- with Amorphous Metal Cores operating across Vijayawada Municipal Corporation.

CREATE TABLE IF NOT EXISTS apcpdcl_dtr_loss_ratings (
    dtr_rating_kva INT PRIMARY KEY,
    nominal_voltage_ratio VARCHAR(30) DEFAULT '11kV / 433V',
    bee_efficiency_level VARCHAR(20) DEFAULT 'LEVEL_2',
    max_total_loss_50pct_watts INT NOT NULL,
    max_total_loss_100pct_watts INT NOT NULL,
    no_load_core_loss_watts INT NOT NULL,
    full_load_copper_loss_watts INT NOT NULL,
    impedance_voltage_pct DECIMAL(4, 2) NOT NULL,
    oil_dielectric_breakdown_kv DECIMAL(4, 1) DEFAULT 40.0,
    top_oil_temp_rise_limit_celsius INT DEFAULT 35
);

INSERT INTO apcpdcl_dtr_loss_ratings VALUES
(16, '11kV / 433V', 'LEVEL_2', 135, 440, 60, 380, 4.50, 40.0, 35),
(25, '11kV / 433V', 'LEVEL_2', 190, 635, 75, 560, 4.50, 40.0, 35),
(63, '11kV / 433V', 'LEVEL_2', 340, 1140, 140, 1000, 4.50, 40.0, 35),
(100, '11kV / 433V', 'LEVEL_2', 475, 1650, 180, 1470, 4.50, 40.0, 35),
(160, '11kV / 433V', 'LEVEL_2', 670, 2180, 245, 1935, 4.50, 40.0, 35),
(200, '11kV / 433V', 'LEVEL_2', 780, 2700, 300, 2400, 4.50, 40.0, 35),
(250, '11kV / 433V', 'LEVEL_2', 920, 3150, 360, 2790, 4.50, 40.0, 35),
(315, '11kV / 433V', 'LEVEL_2', 1100, 3800, 420, 3380, 4.50, 40.0, 35),
(500, '11kV / 433V', 'LEVEL_2', 1510, 5300, 600, 4700, 4.50, 40.0, 35),
(630, '11kV / 433V', 'LEVEL_2', 1860, 6500, 750, 5750, 4.50, 40.0, 35);
