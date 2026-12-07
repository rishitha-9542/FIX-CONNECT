-- ============================================================================
-- FIXCONNECT - Field Telemetry, Geo-Fence Compliance & Safety Analytics Views
-- Compatible with SQLite 3.35+ and MySQL 8.0+
-- ============================================================================

-- 1. Geo-Fence Arrival Compliance by Zone & Booking
DROP VIEW IF EXISTS v_ft_geofence_arrival_compliance;
CREATE VIEW v_ft_geofence_arrival_compliance AS
SELECT
    z.id AS zone_id,
    z.zone_code,
    z.zone_name,
    z.city,
    z.sla_arrival_minutes,
    COUNT(DISTINCT p.booking_id) AS tracked_bookings,
    COUNT(DISTINCT CASE WHEN p.geofence_entered = 1 THEN p.booking_id END) AS geofence_entered_bookings,
    ROUND(
        CASE
            WHEN COUNT(DISTINCT p.booking_id) = 0 THEN 100.0
            ELSE (COUNT(DISTINCT CASE WHEN p.geofence_entered = 1 THEN p.booking_id END) * 100.0)
                 / COUNT(DISTINCT p.booking_id)
        END,
        2
    ) AS geofence_compliance_pct,
    SUM(CASE WHEN p.route_deviation_detected = 1 THEN 1 ELSE 0 END) AS route_anomaly_pings
FROM ft_geofence_zones z
LEFT JOIN ft_checkin_pings p
    ON p.zone_id = z.id
GROUP BY
    z.id,
    z.zone_code,
    z.zone_name,
    z.city,
    z.sla_arrival_minutes;


-- 2. Average ETA Drift & SLA Breach Risk by Geo-Fence Zone & Traffic Band
DROP VIEW IF EXISTS v_ft_eta_drift_by_zone;
CREATE VIEW v_ft_eta_drift_by_zone AS
SELECT
    COALESCE(z.zone_code, 'UNZONED') AS zone_code,
    COALESCE(z.zone_name, 'Unzoned Transit Corridor') AS zone_name,
    COALESCE(z.city, 'Unknown') AS city,
    f.traffic_band,
    COUNT(f.id) AS forecast_samples,
    ROUND(AVG(f.remaining_distance_km), 3) AS avg_remaining_distance_km,
    ROUND(AVG(f.baseline_eta_minutes), 2) AS avg_baseline_eta_min,
    ROUND(AVG(f.projected_eta_minutes), 2) AS avg_projected_eta_min,
    ROUND(AVG(f.eta_drift_minutes), 2) AS avg_eta_drift_min,
    ROUND(AVG(f.drift_pct), 2) AS avg_drift_pct,
    ROUND(AVG(f.sla_risk_score), 2) AS avg_sla_risk_score,
    SUM(CASE WHEN f.breach_predicted = 1 THEN 1 ELSE 0 END) AS predicted_breach_count
FROM ft_eta_forecasts f
LEFT JOIN ft_geofence_zones z
    ON z.id = f.zone_id
GROUP BY
    COALESCE(z.zone_code, 'UNZONED'),
    COALESCE(z.zone_name, 'Unzoned Transit Corridor'),
    COALESCE(z.city, 'Unknown'),
    f.traffic_band;


-- 3. Pre-Repair Safety Checklist Pass Rates by Zone & Appliance Category
DROP VIEW IF EXISTS v_ft_safety_checklist_pass_rates;
CREATE VIEW v_ft_safety_checklist_pass_rates AS
SELECT
    COALESCE(z.zone_code, 'UNZONED') AS zone_code,
    c.appliance_category,
    COUNT(c.id) AS total_checklists,
    SUM(CASE WHEN c.passed = 1 THEN 1 ELSE 0 END) AS passed_checklists,
    SUM(CASE WHEN c.passed = 0 THEN 1 ELSE 0 END) AS failed_checklists,
    SUM(CASE WHEN c.status = 'AUDITED_APPROVED' THEN 1 ELSE 0 END) AS audited_approved_count,
    SUM(CASE WHEN c.status = 'AUDITED_REJECTED' THEN 1 ELSE 0 END) AS audited_rejected_count,
    ROUND(
        CASE
            WHEN COUNT(c.id) = 0 THEN 100.0
            ELSE (SUM(CASE WHEN c.passed = 1 THEN 1 ELSE 0 END) * 100.0) / COUNT(c.id)
        END,
        2
    ) AS pass_rate_pct,
    ROUND(AVG(c.safety_score_pct), 2) AS avg_safety_score_pct,
    ROUND(AVG(c.line_voltage_v), 2) AS avg_line_voltage_v,
    ROUND(AVG(c.neutral_earth_voltage_v), 2) AS avg_neutral_earth_voltage_v
FROM ft_safety_checklists c
LEFT JOIN ft_geofence_zones z
    ON z.id = c.zone_id
GROUP BY
    COALESCE(z.zone_code, 'UNZONED'),
    c.appliance_category;


-- ============================================================================
-- Reference Analytical Queries
-- ============================================================================

-- Q1: Top 10 active zones ranked by highest average ETA drift minutes
-- SELECT zone_code, zone_name, traffic_band, avg_eta_drift_min, avg_sla_risk_score, predicted_breach_count
-- FROM v_ft_eta_drift_by_zone
-- ORDER BY avg_eta_drift_min DESC, avg_sla_risk_score DESC
-- LIMIT 10;

-- Q2: Technicians with failed pre-repair safety checks requiring supervisor audit
-- SELECT technician_id, booking_id, checklist_ref, earthing_status, line_voltage_v, neutral_earth_voltage_v, failure_reasons, submitted_at
-- FROM ft_safety_checklists
-- WHERE passed = 0
-- ORDER BY submitted_at DESC;
