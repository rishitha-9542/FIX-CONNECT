-- ============================================================================
-- FixConnect - Vijayawada Monthly Psychrometric & Climate Normals
-- ============================================================================
-- 30-year climatological normals from India Meteorological Department (IMD Station 43185 - Gannavaram)
-- used for AC sensible vs latent capacity sizing and dehumidification design.

CREATE TABLE IF NOT EXISTS imd_psychrometric_normals (
    month_number INT PRIMARY KEY,
    month_name VARCHAR(20) NOT NULL,
    mean_dry_bulb_celsius DECIMAL(4, 1) NOT NULL,
    mean_max_dry_bulb_celsius DECIMAL(4, 1) NOT NULL,
    mean_min_dry_bulb_celsius DECIMAL(4, 1) NOT NULL,
    mean_relative_humidity_0830_pct DECIMAL(4, 1) NOT NULL,
    mean_relative_humidity_1730_pct DECIMAL(4, 1) NOT NULL,
    mean_wet_bulb_celsius DECIMAL(4, 1) NOT NULL,
    mean_dew_point_celsius DECIMAL(4, 1) NOT NULL,
    design_shf_sensible_heat_factor DECIMAL(4, 2) NOT NULL,
    monsoon_rain_flag BOOLEAN DEFAULT FALSE
);

INSERT INTO imd_psychrometric_normals VALUES
(1, 'January', 24.2, 30.1, 18.3, 76.0, 52.0, 19.8, 16.5, 0.85, FALSE),
(2, 'February', 26.8, 33.2, 20.4, 74.0, 48.0, 21.6, 18.2, 0.84, FALSE),
(3, 'March', 30.1, 36.8, 23.4, 71.0, 45.0, 24.2, 20.5, 0.82, FALSE),
(4, 'April', 32.8, 39.4, 26.2, 68.0, 46.0, 26.4, 22.8, 0.80, FALSE),
(5, 'May', 35.2, 42.1, 28.3, 62.0, 44.0, 27.8, 24.1, 0.78, FALSE),
(6, 'June', 32.6, 38.2, 27.0, 72.0, 58.0, 27.2, 24.6, 0.72, TRUE),
(7, 'July', 29.8, 33.9, 25.7, 82.0, 71.0, 26.5, 24.8, 0.65, TRUE),
(8, 'August', 29.2, 33.1, 25.3, 84.0, 73.0, 26.3, 24.7, 0.64, TRUE),
(9, 'September', 29.5, 33.5, 25.5, 83.0, 72.0, 26.4, 24.8, 0.66, TRUE),
(10, 'October', 28.8, 32.8, 24.8, 80.0, 68.0, 25.5, 23.6, 0.74, TRUE),
(11, 'November', 26.2, 31.0, 21.4, 77.0, 60.0, 22.4, 19.8, 0.82, FALSE),
(12, 'December', 24.1, 29.8, 18.4, 76.0, 55.0, 20.1, 16.8, 0.85, FALSE);
