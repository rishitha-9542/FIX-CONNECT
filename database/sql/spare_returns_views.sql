-- FIXCONNECT Spare Returns & Credit Recovery Summary Views

CREATE VIEW IF NOT EXISTS vw_spare_returns_recovery AS
SELECT
    r.return_reason,
    COUNT(r.id) AS rma_count,
    ROUND(SUM(m.net_credit_inr), 2) AS total_credited_inr,
    ROUND(SUM(m.restocking_fee_inr), 2) AS total_restocking_fees_inr
FROM spr_return_authorizations r
LEFT JOIN spr_credit_memos m ON m.rma_id = r.id
GROUP BY r.return_reason;
