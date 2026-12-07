-- FIXCONNECT Domain 36: Multi-Party Escrow Settlements & Holdback Reserves Views

CREATE OR REPLACE VIEW v_es_technician_payout_summary AS
SELECT
    technician_id,
    COUNT(*) AS instruction_count,
    ROUND(SUM(gross_collected_inr), 2) AS total_gross_inr,
    ROUND(SUM(platform_commission_inr), 2) AS total_commission_inr,
    ROUND(SUM(gst_bucket_inr), 2) AS total_gst_bucket_inr,
    ROUND(SUM(tds_withheld_inr), 2) AS total_tds_inr,
    ROUND(SUM(technician_net_payout_inr), 2) AS total_net_payout_inr
FROM es_split_instructions
GROUP BY technician_id
ORDER BY total_net_payout_inr DESC;

CREATE OR REPLACE VIEW v_es_holdback_exposure AS
SELECT
    status,
    COUNT(*) AS reserve_count,
    ROUND(SUM(reserved_amount_inr), 2) AS total_reserved_inr
FROM es_holdback_reserves
GROUP BY status;
