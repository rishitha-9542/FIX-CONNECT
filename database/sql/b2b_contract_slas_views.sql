-- FIXCONNECT B2B SLA Attainment & Credit Views

CREATE VIEW IF NOT EXISTS vw_b2b_sla_attainment AS
SELECT
    month_tag,
    sla_status,
    COUNT(id) AS account_count,
    ROUND(AVG(achieved_uptime_pct), 2) AS avg_uptime_pct
FROM bcs_monthly_scorecards
GROUP BY month_tag, sla_status;
