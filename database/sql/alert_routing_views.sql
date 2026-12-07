-- FIXCONNECT Operations Incident & On-Call Paging Views

CREATE VIEW IF NOT EXISTS vw_incident_severity_queue AS
SELECT
    severity,
    status,
    COUNT(id) AS incident_count
FROM alr_incidents
GROUP BY severity, status;
