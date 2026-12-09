-- FixConnect Live Video Triage First-Time-Fix Summary View
CREATE OR REPLACE VIEW vw_video_triage_ftfr_summary AS
SELECT
    s.id AS session_id,
    s.session_ref,
    s.customer_id,
    s.appliance_type,
    s.booking_fee_inr,
    s.status,
    f.probable_fault_code,
    f.verdict,
    f.inspection_cap_inr,
    COALESCE(p.sku_code, '') AS prestaged_sku,
    COALESCE(m.visit_avoided, 0) AS visit_avoided,
    COALESCE(m.customer_rating, 0) AS customer_rating
FROM lvt_triage_sessions s
LEFT JOIN lvt_diagnostic_findings f ON f.session_id = s.id
LEFT JOIN lvt_part_prestages p ON p.session_id = s.id
LEFT JOIN lvt_outcome_metrics m ON m.session_id = s.id;
