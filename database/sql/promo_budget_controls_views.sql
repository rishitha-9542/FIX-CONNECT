-- FixConnect Promo Budget Burn Rate View
CREATE OR REPLACE VIEW vw_promo_budget_burn_rate AS
SELECT
    c.id AS campaign_id,
    c.campaign_code,
    c.city_code,
    c.budget_limit_inr,
    c.spent_inr,
    c.status,
    COALESCE(l.is_locked, 0) AS coupon_locked,
    COUNT(DISTINCT t.id) AS circuit_trip_count
FROM pbc_campaign_caps c
LEFT JOIN pbc_coupon_locks l ON l.campaign_id = c.id
LEFT JOIN pbc_circuit_trips t ON t.campaign_id = c.id
GROUP BY c.id, c.campaign_code, c.city_code, c.budget_limit_inr, c.spent_inr, c.status, l.is_locked;
