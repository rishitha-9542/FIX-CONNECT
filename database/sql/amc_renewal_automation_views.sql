-- FIXCONNECT AMC Renewal Funnel & Revenue Views

CREATE VIEW IF NOT EXISTS vw_amc_renewal_funnel AS
SELECT
    status,
    COUNT(id) AS candidate_count,
    ROUND(SUM(base_renewal_inr), 2) AS pipeline_value_inr
FROM amc_expiration_candidates
GROUP BY status;
