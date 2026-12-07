-- FIXCONNECT Partner Onboarding Funnel Analytical Views

CREATE VIEW IF NOT EXISTS vw_partner_onboarding_funnel AS
SELECT
    city_code,
    stage,
    COUNT(id) AS applicant_count,
    ROUND(AVG(readiness_score), 1) AS avg_readiness_score
FROM pob_applications
GROUP BY city_code, stage;

CREATE INDEX IF NOT EXISTS ix_pob_city_stage ON pob_applications (city_code, stage);
