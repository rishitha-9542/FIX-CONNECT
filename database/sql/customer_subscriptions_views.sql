-- FIXCONNECT Customer Subscriptions & Concierge Membership Analytics Views

CREATE VIEW IF NOT EXISTS vw_subscription_mrr_summary AS
SELECT
    p.tier,
    p.billing_cycle,
    COUNT(s.id) AS active_members,
    ROUND(SUM(CASE WHEN p.billing_cycle = 'ANNUAL' THEN p.price_inr / 12.0 ELSE p.price_inr END), 2) AS estimated_mrr_inr,
    ROUND(AVG(s.coverage_claimed_inr), 2) AS avg_claimed_benefit_inr
FROM sub_customer_subscriptions s
JOIN sub_membership_plans p ON p.id = s.plan_id
WHERE s.status = 'ACTIVE'
GROUP BY p.tier, p.billing_cycle;

CREATE VIEW IF NOT EXISTS vw_subscription_dunning_funnel AS
SELECT
    channel,
    status,
    COUNT(id) AS attempt_count,
    ROUND(SUM(amount_due_inr), 2) AS total_amount_at_risk_inr
FROM sub_dunning_attempts
GROUP BY channel, status;

CREATE INDEX IF NOT EXISTS ix_sub_active_customer ON sub_customer_subscriptions (customer_id, status);
CREATE INDEX IF NOT EXISTS ix_sub_redemption_booking ON sub_benefit_redemptions (booking_id, benefit_type);
