-- FIXCONNECT Support Agent Call QA Scorecard Views

CREATE VIEW IF NOT EXISTS vw_support_agent_qa_avg AS
SELECT
    agent_id,
    COUNT(id) AS audit_count,
    ROUND(AVG(weighted_score), 1) AS avg_qa_score,
    SUM(CASE WHEN passed = 1 THEN 1 ELSE 0 END) AS passed_count
FROM cqa_call_audits
GROUP BY agent_id;
