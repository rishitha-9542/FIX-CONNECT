-- FIXCONNECT Customer Ambassador Referral Leaderboard Views

CREATE VIEW IF NOT EXISTS vw_referral_ambassador_leaders AS
SELECT
    tier_code,
    COUNT(id) AS ambassadors_count,
    SUM(verified_count) AS total_verified_referrals,
    ROUND(SUM(total_earned_inr), 2) AS total_rewards_earned_inr
FROM crt_referral_links
GROUP BY tier_code;
