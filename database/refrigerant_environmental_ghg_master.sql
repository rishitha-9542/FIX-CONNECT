-- ============================================================================
-- FixConnect - Refrigerant Environmental Impact, GWP & Kigali Phase-down
-- ============================================================================
-- Ozone Depletion Potential (ODP), Global Warming Potential (GWP 100-yr AR5),
-- ASHRAE 34 flammability & toxicity safety classifications, and India Kigali Amendment schedules.

CREATE TABLE IF NOT EXISTS refrigerant_environmental_ghg_master (
    refrigerant_code VARCHAR(30) PRIMARY KEY,
    chemical_name VARCHAR(150) NOT NULL,
    molecular_formula VARCHAR(60) NOT NULL,
    ashrae_34_safety_class VARCHAR(10) NOT NULL, -- 'A1' (Non-toxic/non-flam), 'A2L' (Mild flam), 'A3' (Highly flam)
    odp_ozone_depletion_potential DECIMAL(5, 3) NOT NULL,
    gwp_100_year_ar5 INT NOT NULL,
    atmospheric_lifetime_years DECIMAL(6, 2) NOT NULL,
    boiling_point_1atm_celsius DECIMAL(5, 2) NOT NULL,
    critical_temperature_celsius DECIMAL(5, 2) NOT NULL,
    kigali_amendment_schedule_group VARCHAR(50) NOT NULL,
    statutory_recovery_mandatory BOOLEAN DEFAULT TRUE,
    recommended_substitute_gas VARCHAR(50)
);

INSERT INTO refrigerant_environmental_ghg_master VALUES
('R-32', 'Difluoromethane', 'CH2F2', 'A2L', 0.000, 675, 5.20, -51.65, 78.11, 'GROUP_2_DEVELOPING_2028_FREEZE', TRUE, 'Low-GWP Native R-32'),
('R-410A', 'Near-azeotropic Blend (50% R32 / 50% R125)', 'CH2F2 / CHF2CF3', 'A1', 0.000, 2088, 17.00, -51.40, 71.34, 'PHASE_DOWN_ACTIVE_2028', TRUE, 'R-32 or R-454B'),
('R-134a', '1,1,1,2-Tetrafluoroethane', 'CH2FCF3', 'A1', 0.000, 1430, 14.00, -26.30, 101.06, 'PHASE_DOWN_ACTIVE_2028', TRUE, 'R-1234yf or R-600a'),
('R-22', 'Chlorodifluoromethane', 'CHClF2', 'A1', 0.055, 1810, 12.00, -40.80, 96.15, 'MONTREAL_PROTOCOL_PHASED_OUT', TRUE, 'R-407C or R-422D'),
('R-600a', 'Isobutane (High Purity >99.5%)', 'CH(CH3)3', 'A3', 0.000, 3, 0.02, -11.70, 134.66, 'NATURAL_REFRIGERANT_EXEMPT', FALSE, 'Self-sustaining Eco Gas'),
('R-290', 'Propane (Refrigerant Grade)', 'C3H8', 'A3', 0.000, 3, 0.03, -42.10, 96.74, 'NATURAL_REFRIGERANT_EXEMPT', FALSE, 'Direct Eco Replacement'),
('R-1234yf', '2,3,3,3-Tetrafluoropropene', 'CF3CF=CH2', 'A2L', 0.000, 1, 0.03, -29.40, 94.70, 'HFO_FOURTH_GEN_APPROVED', TRUE, 'Zero-ODP Ultra-low GWP'),
('R-1234ze(E)', 'trans-1,3,3,3-Tetrafluoroprop-1-ene', 'CF3CH=CHF', 'A2L', 0.000, 1, 0.05, -19.00, 109.40, 'HFO_FOURTH_GEN_APPROVED', TRUE, 'Chiller Centrifugal Eco Gas'),
('R-744', 'Carbon Dioxide (Supercritical / Subcritical)', 'CO2', 'A1', 0.000, 1, 100.00, -78.46, 30.98, 'NATURAL_REFRIGERANT_EXEMPT', FALSE, 'Heat Pump Water Heaters'),
('R-717', 'Anhydrous Ammonia', 'NH3', 'B2L', 0.000, 0, 0.01, -33.33, 132.25, 'NATURAL_REFRIGERANT_EXEMPT', FALSE, 'Industrial Cold Storages');
