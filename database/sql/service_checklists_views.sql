-- FIXCONNECT Appliance SOP Checklist & Safety Compliance Views

CREATE VIEW IF NOT EXISTS vw_sop_safety_compliance AS
SELECT
    t.device_category,
    t.service_type,
    COUNT(e.id) AS total_executions,
    SUM(CASE WHEN e.status = 'SIGNED_OFF' THEN 1 ELSE 0 END) AS signed_off_count,
    SUM(CASE WHEN e.safety_passed = 0 THEN 1 ELSE 0 END) AS safety_failure_count
FROM chk_job_executions e
JOIN chk_sop_templates t ON t.id = e.template_id
GROUP BY t.device_category, t.service_type;
