-- FIXCONNECT Diagnostic Symptom-Part First-Time-Fix Views

CREATE VIEW IF NOT EXISTS vw_diagnostic_fix_rates AS
SELECT
    f.fault_code,
    f.recommended_part_sku,
    COUNT(o.id) AS total_cases,
    SUM(CASE WHEN o.first_time_fix = 1 THEN 1 ELSE 0 END) AS first_time_fixes
FROM dkg_fault_hypotheses f
LEFT JOIN dkg_field_outcomes o ON o.fault_node_id = f.id
GROUP BY f.fault_code, f.recommended_part_sku;
