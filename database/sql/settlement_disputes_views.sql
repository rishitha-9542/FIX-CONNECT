-- FIXCONNECT Settlement Disputes & Credit Adjustments Views

CREATE VIEW IF NOT EXISTS vw_settlement_dispute_summary AS
SELECT
    dispute_category,
    status,
    COUNT(id) AS ticket_count,
    ROUND(SUM(claimed_amount_inr), 2) AS total_claimed_inr
FROM sdp_dispute_tickets
GROUP BY dispute_category, status;
