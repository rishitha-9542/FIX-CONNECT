-- FIXCONNECT Domain 37: Technician Skill Certification & Licensing Views

CREATE OR REPLACE VIEW v_sc_active_license_coverage AS
SELECT
    t.device_category,
    t.safety_tier,
    l.status,
    COUNT(*) AS license_count,
    ROUND(AVG(l.practical_score), 1) AS avg_practical_score
FROM sc_tech_licenses l
JOIN sc_cert_tracks t ON t.id = l.track_id
GROUP BY t.device_category, t.safety_tier, l.status;

CREATE OR REPLACE VIEW v_sc_eligibility_pass_rates AS
SELECT
    device_category,
    COUNT(*) AS total_checks,
    SUM(CASE WHEN eligible = 1 THEN 1 ELSE 0 END) AS eligible_count
FROM sc_eligibility_checks
GROUP BY device_category;
