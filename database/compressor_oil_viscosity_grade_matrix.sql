-- ============================================================================
-- FixConnect - Compressor Lubricant Viscosity Grade & Refrigerant Solubility
-- ============================================================================
-- Tribological viscosity grades, kinematic viscosity at 40°C & 100°C (cSt),
-- and critical solution temperatures across ISO VG classes.

CREATE TABLE IF NOT EXISTS compressor_oil_grade_matrix (
    oil_id VARCHAR(50) PRIMARY KEY,
    trade_name VARCHAR(150) NOT NULL,
    base_chemistry VARCHAR(50) NOT NULL, -- 'POE', 'PVE', 'MINERAL_OIL', 'ALKYLBENZENE'
    iso_viscosity_grade INT NOT NULL,
    kinematic_viscosity_40c_cst DECIMAL(5, 2) NOT NULL,
    kinematic_viscosity_100c_cst DECIMAL(4, 2) NOT NULL,
    viscosity_index INT NOT NULL,
    pour_point_celsius DECIMAL(4, 1) NOT NULL,
    flash_point_celsius DECIMAL(5, 1) NOT NULL,
    dielectric_strength_kv DECIMAL(4, 1) DEFAULT 35.0,
    primary_compatible_refrigerant VARCHAR(30) NOT NULL,
    shelf_life_unopened_months INT DEFAULT 36
);

INSERT INTO compressor_oil_grade_matrix VALUES
('OIL-EMK-RL32H', 'Emkarate RL 32H Polyolester', 'POE', 32, 32.50, 5.80, 125, -46.0, 240.0, 42.0, 'R134a / R32', 36),
('OIL-EMK-RL68H', 'Emkarate RL 68H Polyolester', 'POE', 68, 66.60, 9.40, 120, -39.0, 270.0, 45.0, 'R410A / R32', 36),
('OIL-IDM-FVC68D', 'Idemitsu Daphne Hermetic Oil FVC68D', 'PVE', 68, 66.80, 8.10, 85, -37.5, 204.0, 40.0, 'R410A / R32', 48),
('OIL-SUN-3GS', 'Suniso 3GS Naphthenic Mineral Oil', 'MINERAL_OIL', 32, 30.00, 4.40, 55, -40.0, 168.0, 30.0, 'R600a / R22', 60),
('OIL-SUN-4GS', 'Suniso 4GS Naphthenic Mineral Oil', 'MINERAL_OIL', 68, 55.00, 6.00, 50, -36.0, 179.0, 30.0, 'R22', 60),
('OIL-ZER-ZEROL150', 'Shrieve Zerol 150 Alkylbenzene', 'ALKYLBENZENE', 32, 29.50, 4.20, 60, -42.0, 175.0, 35.0, 'R22 Retrofit', 60),
('OIL-TOTAL-PLANET', 'Total Planetelf ACD 32 POE', 'POE', 32, 32.00, 6.00, 135, -54.0, 250.0, 40.0, 'R134a', 36);
