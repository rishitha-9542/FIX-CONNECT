-- FIXCONNECT Domain 32: Dispatch Wave & Route Optimization Views

CREATE OR REPLACE VIEW v_ro_wave_utilization_summary AS
SELECT
    w.wave_code,
    w.service_date,
    w.zone_name,
    w.shift_window,
    COUNT(s.id) AS total_stops,
    ROUND(w.total_distance_km, 2) AS total_distance_km,
    ROUND(w.estimated_drive_min, 1) AS estimated_drive_min,
    ROUND(w.fuel_budget_inr, 2) AS fuel_budget_inr,
    w.status
FROM ro_wave_plans w
LEFT JOIN ro_route_stops s ON s.wave_id = w.id
GROUP BY w.id, w.wave_code, w.service_date, w.zone_name, w.shift_window, w.total_distance_km, w.estimated_drive_min, w.fuel_budget_inr, w.status
ORDER BY w.service_date DESC;

CREATE OR REPLACE VIEW v_ro_technician_mileage_audit AS
SELECT
    technician_id,
    COUNT(*) AS claim_count,
    ROUND(SUM(planned_distance_km), 2) AS total_planned_km,
    ROUND(SUM(claimed_distance_km), 2) AS total_claimed_km,
    ROUND(SUM(reimbursement_inr), 2) AS total_reimbursement_inr,
    SUM(CASE WHEN status = 'FLAGGED' THEN 1 ELSE 0 END) AS flagged_claims
FROM ro_mileage_claims
GROUP BY technician_id
ORDER BY total_claimed_km DESC;

CREATE OR REPLACE VIEW v_ro_emergency_detour_summary AS
SELECT
    urgency_tier,
    decision,
    COUNT(*) AS insertion_count,
    ROUND(AVG(marginal_detour_km), 2) AS avg_detour_km,
    ROUND(AVG(marginal_delay_min), 1) AS avg_delay_min
FROM ro_emergency_insertions
GROUP BY urgency_tier, decision
ORDER BY insertion_count DESC;
