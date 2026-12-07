-- FIXCONNECT Technician PPE Compliance & Lockout Views

CREATE VIEW IF NOT EXISTS vw_ppe_compliance_status AS
SELECT
    status,
    COUNT(id) AS kit_count
FROM tsg_gear_kits
GROUP BY status;
