-- FixConnect TDS Form-16A Readiness View
CREATE OR REPLACE VIEW vw_tds_form16a_readiness AS
SELECT
    b.id AS batch_id,
    b.batch_ref,
    b.fiscal_period,
    b.section_code,
    b.total_deducted_inr,
    b.status,
    COUNT(DISTINCT a.id) AS allocation_count,
    COUNT(DISTINCT c.id) AS certificates_issued
FROM gtc_challan_batches b
LEFT JOIN gtc_tech_allocations a ON a.batch_id = b.id
LEFT JOIN gtc_form16a_certs c ON c.batch_id = b.id
GROUP BY b.id, b.batch_ref, b.fiscal_period, b.section_code, b.total_deducted_inr, b.status;
