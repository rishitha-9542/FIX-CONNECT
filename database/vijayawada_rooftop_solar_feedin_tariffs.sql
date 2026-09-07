-- ============================================================================
-- FixConnect - Vijayawada Rooftop Solar, APERC Feed-in Tariffs & GHI Database
-- ============================================================================
-- Andhra Pradesh Electricity Regulatory Commission (APERC) solar net-metering schedules,
-- Global Horizontal Irradiance (GHI), and feeder solar penetration quotas across VMC wards.

CREATE TABLE IF NOT EXISTS ward_solar_insolation (
    ward_id INT PRIMARY KEY,
    ward_name VARCHAR(150) NOT NULL,
    division_name VARCHAR(100) NOT NULL,
    avg_annual_ghi_kwh_m2_day DECIMAL(4, 2) NOT NULL,
    peak_sun_hours_summer DECIMAL(4, 2) NOT NULL,
    peak_sun_hours_monsoon DECIMAL(4, 2) NOT NULL,
    peak_sun_hours_winter DECIMAL(4, 2) NOT NULL,
    transformer_solar_hosting_capacity_kw DECIMAL(8, 2) NOT NULL,
    current_installed_solar_kw DECIMAL(8, 2) NOT NULL,
    rooftop_density_pct DECIMAL(5, 2) NOT NULL,
    aperc_feedin_tariff_inr_kwh DECIMAL(4, 2) DEFAULT 2.25
);

INSERT INTO ward_solar_insolation VALUES
(1, 'Tarapet Old Quarter', 'One Town West', 5.42, 6.20, 3.80, 5.10, 250.00, 48.00, 82.50, 2.25),
(2, 'Kaleswara Rao Market', 'One Town West', 5.40, 6.18, 3.80, 5.08, 300.00, 62.50, 88.00, 2.25),
(3, 'Brahmana Street Heritage', 'One Town West', 5.38, 6.15, 3.75, 5.05, 200.00, 35.00, 78.00, 2.25),
(4, 'Chittinagar Tunnel Road', 'One Town North', 5.45, 6.25, 3.85, 5.12, 280.00, 55.00, 72.00, 2.25),
(5, 'Kabela Hillside Ward', 'One Town North', 5.50, 6.30, 3.90, 5.20, 220.00, 40.00, 65.00, 2.25),
(6, 'Vidyadharapuram Urban', 'Vijayawada West', 5.48, 6.28, 3.88, 5.18, 400.00, 110.00, 68.50, 2.25),
(7, 'M.G. Road Commercial', 'Governorpet Central', 5.44, 6.22, 3.82, 5.12, 500.00, 185.00, 92.00, 2.25),
(8, 'Patamata Commercial Hub', 'Patamata East', 5.52, 6.35, 3.92, 5.25, 600.00, 245.00, 85.00, 2.25),
(9, 'Polyclinic Road Medical', 'Patamata Central', 5.50, 6.32, 3.90, 5.22, 450.00, 160.00, 76.00, 2.25),
(10, 'Auto Nagar Industrial Zone', 'Auto Nagar East', 5.58, 6.45, 4.02, 5.35, 1200.00, 680.00, 55.00, 2.25),
(11, 'Kanuru Cross Commercial', 'Auto Nagar East', 5.55, 6.40, 3.98, 5.30, 800.00, 390.00, 62.00, 2.25),
(12, 'Pantakaluva Road Green', 'Patamata South', 5.51, 6.34, 3.91, 5.24, 350.00, 125.00, 70.00, 2.25),
(13, 'Bandar Locks Urban', 'Governorpet South', 5.43, 6.20, 3.80, 5.10, 260.00, 72.00, 80.00, 2.25),
(14, 'Gunadala Shrine North', 'Gunadala North', 5.49, 6.30, 3.86, 5.20, 420.00, 150.00, 69.00, 2.25),
(15, 'Ramavarappadu Junction', 'Gunadala East', 5.53, 6.38, 3.94, 5.28, 550.00, 210.00, 74.00, 2.25),
(16, 'Prasadampadu Suburb', 'Vijayawada Rural', 5.56, 6.42, 3.98, 5.32, 500.00, 195.00, 58.00, 2.25),
(17, 'Enikepadu Industrial Belt', 'Vijayawada Rural', 5.60, 6.48, 4.05, 5.38, 1000.00, 540.00, 48.00, 2.25),
(18, 'Ajit Singh Nagar Central', 'Singh Nagar North', 5.46, 6.24, 3.84, 5.14, 480.00, 165.00, 84.00, 2.25),
(19, 'Kandrika Slum Colony', 'Singh Nagar North', 5.44, 6.22, 3.82, 5.12, 280.00, 65.00, 75.00, 2.25),
(20, 'Pipula Road Mixed', 'Singh Nagar North', 5.47, 6.26, 3.86, 5.16, 320.00, 95.00, 71.00, 2.25),
(21, 'Payakapuram Housing Board', 'Singh Nagar North', 5.48, 6.28, 3.88, 5.18, 450.00, 140.00, 79.00, 2.25),
(22, 'Governorpet Textile Center', 'Governorpet Central', 5.42, 6.18, 3.78, 5.08, 520.00, 205.00, 95.00, 2.25),
(23, 'Hanumanpet GGH Complex', 'Governorpet Central', 5.43, 6.20, 3.80, 5.10, 460.00, 175.00, 91.00, 2.25),
(24, 'Arundalpet Residential', 'Governorpet Central', 5.45, 6.22, 3.82, 5.12, 380.00, 130.00, 86.00, 2.25),
(25, 'Suryaraopet Residential', 'Governorpet Central', 5.46, 6.25, 3.84, 5.15, 390.00, 145.00, 85.00, 2.25),
(26, 'One Town Durga Ghat', 'One Town West', 5.39, 6.16, 3.76, 5.06, 320.00, 85.00, 88.00, 2.25),
(27, 'Mallikarjunapet Old Ward', 'One Town West', 5.40, 6.18, 3.78, 5.08, 250.00, 60.00, 87.00, 2.25),
(28, 'Islampet Quarter', 'One Town West', 5.41, 6.19, 3.79, 5.09, 270.00, 68.00, 89.00, 2.25),
(29, 'Bhavanipuram Swathi Center', 'Vijayawada West', 5.47, 6.27, 3.87, 5.17, 500.00, 190.00, 77.00, 2.25),
(30, 'Kummaripalem Market Center', 'Vijayawada West', 5.46, 6.25, 3.85, 5.15, 420.00, 145.00, 82.00, 2.25),
(31, 'Gollapudi Tollgate Corridor', 'Vijayawada West', 5.52, 6.36, 3.94, 5.26, 600.00, 260.00, 64.00, 2.25),
(32, 'Jupudi Industrial Fringe', 'Vijayawada West', 5.56, 6.42, 4.00, 5.32, 750.00, 320.00, 52.00, 2.25),
(33, 'Kabela Hillock Ridge Top', 'One Town North', 5.52, 6.34, 3.92, 5.24, 240.00, 50.00, 61.00, 2.25),
(34, 'Gannavaram Airport Road', 'Vijayawada Rural', 5.59, 6.46, 4.04, 5.36, 900.00, 480.00, 45.00, 2.25),
(35, 'Tadepalli Krishna South', 'Vijayawada South', 5.50, 6.32, 3.90, 5.22, 480.00, 170.00, 72.00, 2.25);
