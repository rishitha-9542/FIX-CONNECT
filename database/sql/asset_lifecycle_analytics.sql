-- FIXCONNECT Domain 31: Asset Lifecycle Analytics & Maintenance Intelligence Views

CREATE OR REPLACE VIEW v_al_category_fleet_health AS
SELECT
    category,
    COUNT(*) AS total_assets,
    ROUND(AVG(health_score), 2) AS avg_health_score,
    ROUND(SUM(purchase_price_inr), 2) AS gross_asset_value_inr,
    ROUND(SUM(cumulative_repair_spend_inr), 2) AS total_repair_spend_inr,
    SUM(CASE WHEN status = 'MAINTENANCE_DUE' THEN 1 ELSE 0 END) AS maintenance_due_count
FROM al_appliance_assets
GROUP BY category
ORDER BY total_assets DESC;

CREATE OR REPLACE VIEW v_al_recurring_error_hotspots AS
SELECT
    a.category,
    t.error_code,
    t.component_subsystem,
    t.severity,
    COUNT(*) AS occurrence_count,
    ROUND(AVG(t.estimated_repair_cost_inr), 2) AS avg_est_repair_inr
FROM al_error_telemetry t
JOIN al_appliance_assets a ON a.id = t.asset_id
GROUP BY a.category, t.error_code, t.component_subsystem, t.severity
ORDER BY occurrence_count DESC;

CREATE OR REPLACE VIEW v_al_pm_compliance_summary AS
SELECT
    priority,
    status,
    COUNT(*) AS schedule_count,
    ROUND(SUM(estimated_cost_inr), 2) AS projected_pm_spend_inr
FROM al_pm_schedules
GROUP BY priority, status
ORDER BY priority, status;

CREATE OR REPLACE VIEW v_al_ber_replacement_candidates AS
SELECT
    a.asset_code,
    a.customer_id,
    a.category,
    a.brand,
    a.model_number,
    e.evaluation_ref,
    e.proposed_repair_cost_inr,
    e.depreciated_book_value_inr,
    e.ber_ratio,
    e.payback_months,
    e.recommendation
FROM al_repair_evaluations e
JOIN al_appliance_assets a ON a.id = e.asset_id
WHERE e.recommendation IN ('REPLACE_RECOMMENDED', 'MONITOR_AND_PLAN')
ORDER BY e.ber_ratio DESC;
