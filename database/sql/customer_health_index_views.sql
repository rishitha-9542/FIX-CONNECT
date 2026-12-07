-- FixConnect Customer Churn Retention Summary View
CREATE OR REPLACE VIEW vw_customer_churn_retention_summary AS
SELECT
    s.id AS snapshot_id,
    s.snapshot_ref,
    s.customer_id,
    s.health_score,
    s.risk_tier,
    s.cancellations_90d,
    COUNT(DISTINCT o.id) AS offers_issued,
    SUM(CASE WHEN l.retained = 1 THEN 1 ELSE 0 END) AS customers_retained
FROM chi_health_snapshots s
LEFT JOIN chi_retention_offers o ON o.snapshot_id = s.id
LEFT JOIN chi_outcome_logs l ON l.offer_id = o.id
GROUP BY s.id, s.snapshot_ref, s.customer_id, s.health_score, s.risk_tier, s.cancellations_90d;
