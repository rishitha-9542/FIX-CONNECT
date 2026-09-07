-- ============================================================================
-- FixConnect - Vijayawada Cooling Tower Water Chemistry & Biocide Database
-- ============================================================================
-- Chemical water treatment parameters, Cycles of Concentration (CoC),
-- blowdown volumes, and Legionella pneumophila bacterial risk controls.

CREATE TABLE IF NOT EXISTS cooling_tower_chemistry_profiles (
    tower_id VARCHAR(50) PRIMARY KEY,
    facility_name VARCHAR(150) NOT NULL,
    locality VARCHAR(100) NOT NULL,
    ward_id INT NOT NULL,
    cooling_capacity_tons INT NOT NULL,
    circulation_rate_gpm INT NOT NULL,
    cycles_of_concentration DECIMAL(4, 2) NOT NULL,
    makeup_water_tds_ppm DECIMAL(6, 2) NOT NULL,
    recirculating_water_tds_ppm DECIMAL(7, 2) NOT NULL,
    ph_operating_range VARCHAR(20) DEFAULT '8.2 - 8.8',
    biocide_type VARCHAR(60) NOT NULL, -- 'OXIDIZING_SODIUM_HYPOCHLORITE', 'NON_OXIDIZING_ISOTHIAZOLIN'
    biocide_dosing_schedule VARCHAR(50) DEFAULT 'BI_WEEKLY_SHOCK',
    legionella_pcr_last_cfu_l INT DEFAULT 0,
    blowdown_flow_rate_gpm DECIMAL(5, 2) NOT NULL,
    daily_evaporation_loss_liters INT NOT NULL
);

INSERT INTO cooling_tower_chemistry_profiles VALUES
('CT-PVP-01', 'PVP Square Mall Central Tower 1', 'M.G. Road', 7, 650, 1950, 4.20, 195.00, 819.00, '8.3 - 8.6', 'OXIDIZING_SODIUM_HYPOCHLORITE', 'BI_WEEKLY_SHOCK', 0, 15.20, 42000),
('CT-PVP-02', 'PVP Square Mall Central Tower 2', 'M.G. Road', 7, 600, 1800, 4.10, 195.00, 799.50, '8.3 - 8.6', 'NON_OXIDIZING_ISOTHIAZOLIN', 'BI_WEEKLY_SHOCK', 0, 14.50, 39000),
('CT-TREND-01', 'Trendset Mall Cooling Tower A', 'Benz Circle', 8, 500, 1500, 3.80, 220.00, 836.00, '8.2 - 8.5', 'OXIDIZING_SODIUM_HYPOCHLORITE', 'WEEKLY_CONTINUOUS', 0, 13.40, 32500),
('CT-TREND-02', 'Trendset Mall Cooling Tower B', 'Benz Circle', 8, 480, 1440, 3.80, 220.00, 836.00, '8.2 - 8.5', 'NON_OXIDIZING_ISOTHIAZOLIN', 'BI_WEEKLY_SHOCK', 0, 12.80, 31200),
('CT-GGH-01', 'New GGH Hospital Trauma HVAC Tower 1', 'Gunadala', 14, 900, 2700, 4.50, 210.00, 945.00, '8.4 - 8.7', 'OXIDIZING_SODIUM_HYPOCHLORITE', 'WEEKLY_CONTINUOUS', 0, 19.30, 58500),
('CT-GGH-02', 'New GGH Hospital Inpatient Tower 2', 'Gunadala', 14, 900, 2700, 4.50, 210.00, 945.00, '8.4 - 8.7', 'OXIDIZING_SODIUM_HYPOCHLORITE', 'WEEKLY_CONTINUOUS', 0, 19.30, 58500),
('CT-TAJ-01', 'Taj Gateway MG Road Tower', 'M.G. Road', 7, 520, 1560, 4.00, 195.00, 780.00, '8.3 - 8.6', 'NON_OXIDIZING_ISOTHIAZOLIN', 'BI_WEEKLY_SHOCK', 0, 13.00, 33800),
('CT-NOVO-01', 'Novotel Varun Benz Circle Tower', 'Benz Circle', 8, 700, 2100, 4.20, 220.00, 924.00, '8.3 - 8.6', 'OXIDIZING_SODIUM_HYPOCHLORITE', 'BI_WEEKLY_SHOCK', 0, 16.40, 45500),
('CT-AIRP-01', 'Vijayawada Airport International Terminal Tower', 'Gannavaram', 34, 950, 2850, 3.50, 430.00, 1505.00, '8.1 - 8.4', 'OXIDIZING_SODIUM_HYPOCHLORITE', 'WEEKLY_CONTINUOUS', 0, 28.50, 61800);
