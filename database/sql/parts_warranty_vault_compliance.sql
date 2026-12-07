-- FIXCONNECT Domain 34: Parts Authenticity & Refrigerant Handling Compliance Views

CREATE OR REPLACE VIEW v_pw_seal_authenticity_summary AS
SELECT
    manufacturer,
    part_sku,
    status,
    COUNT(*) AS seal_count,
    SUM(verification_count) AS total_scans
FROM pw_authenticity_seals
GROUP BY manufacturer, part_sku, status
ORDER BY seal_count DESC;

CREATE OR REPLACE VIEW v_pw_refrigerant_compliance_audit AS
SELECT
    technician_id,
    refrigerant_type,
    COUNT(*) AS job_count,
    ROUND(SUM(weight_issued_grams), 1) AS total_issued_g,
    ROUND(SUM(weight_charged_grams), 1) AS total_charged_g,
    ROUND(SUM(weight_recovered_grams), 1) AS total_recovered_g,
    ROUND(SUM(unaccounted_loss_grams), 1) AS total_loss_g,
    SUM(CASE WHEN compliance_status <> 'COMPLIANT' THEN 1 ELSE 0 END) AS violation_count
FROM pw_refrigerant_logs
GROUP BY technician_id, refrigerant_type;
