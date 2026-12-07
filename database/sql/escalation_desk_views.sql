-- FIXCONNECT Executive Grievances & Goodwill SLA Views

CREATE VIEW IF NOT EXISTS vw_grievance_rca_breakdown AS
SELECT
    category,
    COUNT(id) AS ticket_count
FROM esc_root_cause_logs
GROUP BY category;
