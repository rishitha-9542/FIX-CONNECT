-- ============================================================================
-- FixConnect - Central Electricity Authority Harmonic Distortion Limits
-- ============================================================================
-- Indian Electricity Grid Code (IEGC) and IEEE 519-2022 Voltage & Current
-- Total Harmonic Distortion (THD) limits for 11kV / 415V / 230V distribution networks.

CREATE TABLE IF NOT EXISTS harmonic_distortion_iegc_limits (
    point_of_common_coupling_kv VARCHAR(30) PRIMARY KEY,
    nominal_voltage_level VARCHAR(30) NOT NULL,
    max_individual_harmonic_pct DECIMAL(4, 2) NOT NULL,
    max_total_harmonic_distortion_v_thd_pct DECIMAL(4, 2) NOT NULL,
    max_total_demand_distortion_i_tdd_pct DECIMAL(4, 2) NOT NULL,
    statutory_standard_ref VARCHAR(100) DEFAULT 'IEEE 519-2022 / CEA Grid Standards',
    inverter_pwm_carrier_frequency_khz DECIMAL(4, 1) DEFAULT 16.0
);

INSERT INTO harmonic_distortion_iegc_limits VALUES
('PCC-LV-230V', 'Single Phase 230V Domestic', 3.00, 5.00, 8.00, 'IEEE 519-2022 / CEA Grid Standards', 16.0),
('PCC-LV-415V', 'Three Phase 415V Commercial', 3.00, 5.00, 5.00, 'IEEE 519-2022 / CEA Grid Standards', 16.0),
('PCC-MV-11KV', 'Medium Voltage 11kV Distribution', 3.00, 5.00, 5.00, 'IEEE 519-2022 / CEA Grid Standards', 10.0),
('PCC-HV-33KV', 'High Voltage 33kV Sub-Transmission', 1.50, 2.50, 4.00, 'IEEE 519-2022 / CEA Grid Standards', 8.0),
('PCC-EHV-132KV', 'Extra High Voltage 132kV Grid', 1.00, 1.50, 2.50, 'IEEE 519-2022 / CEA Grid Standards', 4.0);
