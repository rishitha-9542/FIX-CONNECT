-- ============================================================================
-- FIXCONNECT - Domain 26: Customer Feedback, NPS Surveys & Review Moderation
-- Analytical SQL Views & Aggregation Queries (MySQL 8+ / SQLite 3+ Compatible)
-- ============================================================================

-- 1. Monthly NPS Breakdown & 4-Dimension CSAT View
CREATE OR REPLACE VIEW v_cf_monthly_nps_breakdown AS
SELECT
    cohort_month,
    appliance_category,
    COUNT(*) AS total_responses,
    SUM(CASE WHEN nps_category = 'PROMOTER' THEN 1 ELSE 0 END) AS promoter_count,
    SUM(CASE WHEN nps_category = 'PASSIVE' THEN 1 ELSE 0 END) AS passive_count,
    SUM(CASE WHEN nps_category = 'DETRACTOR' THEN 1 ELSE 0 END) AS detractor_count,
    ROUND(
        ((SUM(CASE WHEN nps_category = 'PROMOTER' THEN 1 ELSE 0 END) * 100.0) / COUNT(*))
        - ((SUM(CASE WHEN nps_category = 'DETRACTOR' THEN 1 ELSE 0 END) * 100.0) / COUNT(*)),
        2
    ) AS net_promoter_score,
    ROUND(AVG(weighted_csat_score), 2) AS avg_weighted_csat,
    ROUND(AVG(punctuality_rating), 2) AS avg_punctuality,
    ROUND(AVG(cleanliness_rating), 2) AS avg_cleanliness,
    ROUND(AVG(transparency_rating), 2) AS avg_transparency,
    ROUND(AVG(explanation_clarity_rating), 2) AS avg_explanation_clarity
FROM cf_survey_responses
GROUP BY cohort_month, appliance_category;


-- 2. Technician CSAT & NPS Leaderboard View
CREATE OR REPLACE VIEW v_cf_technician_csat_leaderboard AS
SELECT
    r.technician_id,
    t.name AS technician_name,
    t.specialty AS technician_specialty,
    COUNT(r.id) AS total_surveys,
    ROUND(AVG(r.weighted_csat_score), 2) AS avg_weighted_csat,
    ROUND(AVG(r.punctuality_rating), 2) AS avg_punctuality,
    ROUND(AVG(r.cleanliness_rating), 2) AS avg_cleanliness,
    ROUND(AVG(r.transparency_rating), 2) AS avg_transparency,
    ROUND(AVG(r.explanation_clarity_rating), 2) AS avg_explanation_clarity,
    SUM(CASE WHEN r.nps_category = 'PROMOTER' THEN 1 ELSE 0 END) AS promoters,
    SUM(CASE WHEN r.nps_category = 'DETRACTOR' THEN 1 ELSE 0 END) AS detractors,
    ROUND(
        ((SUM(CASE WHEN r.nps_category = 'PROMOTER' THEN 1 ELSE 0 END) * 100.0) / COUNT(r.id))
        - ((SUM(CASE WHEN r.nps_category = 'DETRACTOR' THEN 1 ELSE 0 END) * 100.0) / COUNT(r.id)),
        2
    ) AS technician_nps
FROM cf_survey_responses r
JOIN technicians t ON t.id = r.technician_id
GROUP BY r.technician_id, t.name, t.specialty;


-- 3. Detractor Recovery SLA Performance View
CREATE OR REPLACE VIEW v_cf_detractor_sla_summary AS
SELECT
    priority,
    status,
    COUNT(*) AS ticket_count,
    SUM(
        CASE
            WHEN status NOT IN ('RESOLVED', 'CLOSED_UNREACHABLE')
             AND sla_due_at < CURRENT_TIMESTAMP
            THEN 1 ELSE 0
        END
    ) AS sla_breached_count,
    ROUND(COALESCE(SUM(compensation_inr), 0), 2) AS total_compensation_inr,
    ROUND(AVG(follow_up_nps_score - nps_score), 2) AS avg_nps_recovery_lift
FROM cf_detractor_recoveries
GROUP BY priority, status;


-- 4. Review Moderation Queue Health Query
SELECT
    m.status AS moderation_status,
    m.reason_code,
    COUNT(*) AS ticket_count,
    SUM(CASE WHEN m.auto_flagged = 1 THEN 1 ELSE 0 END) AS auto_flagged_count,
    ROUND(AVG(m.toxicity_score), 3) AS avg_toxicity_score
FROM cf_review_moderations m
GROUP BY m.status, m.reason_code
ORDER BY ticket_count DESC;
