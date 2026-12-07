-- FixConnect Dispatch Pincode SLA Heatmap View
CREATE OR REPLACE VIEW vw_dispatch_pincode_heatmap AS
SELECT
    b.id AS bucket_id,
    b.pincode,
    b.hour_slot,
    b.avg_dispatch_mins,
    b.sla_target_mins,
    b.breach_level,
    COUNT(DISTINCT a.id) AS alerts_triggered,
    COALESCE(SUM(r.tech_count), 0) AS techs_reallocated
FROM dsh_zone_buckets b
LEFT JOIN dsh_zone_alerts a ON a.bucket_id = b.id
LEFT JOIN dsh_shift_reallocs r ON r.alert_id = a.id
GROUP BY b.id, b.pincode, b.hour_slot, b.avg_dispatch_mins, b.sla_target_mins, b.breach_level;
