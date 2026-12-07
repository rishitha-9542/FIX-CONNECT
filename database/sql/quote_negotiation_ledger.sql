-- ============================================================================
-- FIXCONNECT - Domain 28: Multi-Option Quote Negotiation & Revision Ledger SQL
-- Views & analytical queries for:
--   1. Tier conversion rates (OEM vs Certified Aftermarket vs Eco-Refurbished)
--   2. Average counter-offer discount % & acceptance rates
--   3. Locked quote 18% GST, INR 199 inspection offset & margin leakage summaries
--   4. Immutable revision ledger audit & deferral protection tracking
-- ============================================================================

CREATE OR REPLACE VIEW vw_qn_tier_conversion_rates AS
SELECT
    t.tier_code,
    t.tier_label,
    COUNT(DISTINCT b.id) AS total_bundles_offered,
    SUM(CASE WHEN b.status = 'LOCKED' AND b.locked_tier_id = t.id THEN 1 ELSE 0 END) AS locked_tier_count,
    ROUND(
        100.0 * SUM(CASE WHEN b.status = 'LOCKED' AND b.locked_tier_id = t.id THEN 1 ELSE 0 END)
        / NULLIF(COUNT(DISTINCT CASE WHEN b.status = 'LOCKED' THEN b.id END), 0),
        2
    ) AS share_of_locked_quotes_pct,
    ROUND(
        AVG(CASE WHEN b.status = 'LOCKED' AND b.locked_tier_id = t.id THEN t.net_payable_inr END),
        2
    ) AS avg_locked_net_payable_inr,
    ROUND(
        AVG(CASE WHEN b.status = 'LOCKED' AND b.locked_tier_id = t.id THEN t.margin_pct END),
        2
    ) AS avg_realized_margin_pct
FROM qn_option_tiers t
JOIN qn_package_bundles b ON b.id = t.bundle_id
GROUP BY t.tier_code, t.tier_label;


CREATE OR REPLACE VIEW vw_qn_counter_offer_discount_stats AS
SELECT
    t.tier_code,
    COUNT(c.id) AS total_counter_offers,
    SUM(CASE WHEN c.status = 'ACCEPTED' THEN 1 ELSE 0 END) AS accepted_count,
    SUM(CASE WHEN c.status = 'COUNTERED' THEN 1 ELSE 0 END) AS revised_count,
    SUM(CASE WHEN c.status = 'REJECTED' THEN 1 ELSE 0 END) AS rejected_count,
    ROUND(AVG(c.requested_discount_pct), 2) AS avg_requested_discount_pct,
    ROUND(
        AVG(CASE WHEN c.status = 'ACCEPTED' THEN c.requested_discount_pct END),
        2
    ) AS avg_accepted_discount_pct,
    ROUND(
        100.0 * SUM(CASE WHEN c.status = 'ACCEPTED' THEN 1 ELSE 0 END) / NULLIF(COUNT(c.id), 0),
        2
    ) AS acceptance_rate_pct,
    ROUND(AVG(c.projected_margin_pct), 2) AS avg_projected_margin_pct
FROM qn_counter_offers c
JOIN qn_option_tiers t ON t.id = c.tier_id
GROUP BY t.tier_code;


CREATE OR REPLACE VIEW vw_qn_locked_quote_gst_summary AS
SELECT
    b.appliance_category,
    COUNT(b.id) AS locked_quote_count,
    SUM(t.taxable_subtotal_inr) AS total_taxable_subtotal_inr,
    SUM(t.gst_amount_inr) AS total_gst_18pct_inr,
    ROUND(SUM(t.gst_amount_inr) / 2.0, 2) AS total_cgst_9pct_inr,
    ROUND(SUM(t.gst_amount_inr) / 2.0, 2) AS total_sgst_9pct_inr,
    SUM(t.inspection_offset_inr) AS total_inspection_offset_inr,
    SUM(t.net_payable_inr) AS total_final_payable_inr,
    SUM(t.bundle_discount_inr + t.counter_discount_inr) AS total_discount_leakage_inr,
    SUM(t.margin_inr) AS total_gross_margin_inr
FROM qn_package_bundles b
JOIN qn_option_tiers t ON t.id = b.locked_tier_id
WHERE b.status = 'LOCKED'
GROUP BY b.appliance_category;


CREATE OR REPLACE VIEW vw_qn_revision_audit_trail AS
SELECT
    r.id AS revision_id,
    r.revision_ref,
    b.bundle_ref,
    b.booking_id,
    b.appliance_category,
    r.revision_no,
    r.event_type,
    r.actor_role,
    r.selected_tier_code,
    r.taxable_subtotal_inr,
    r.gst_amount_inr,
    r.inspection_fee_inr,
    r.inspection_offset_inr,
    r.final_payable_inr,
    r.margin_leakage_inr,
    r.lock_hash,
    r.created_at
FROM qn_lock_revisions r
JOIN qn_package_bundles b ON b.id = r.bundle_id;


-- Analytical Query A: Tier conversion rate comparison (OEM vs Certified Aftermarket vs Eco-Refurbished)
SELECT
    tier_code,
    tier_label,
    total_bundles_offered,
    locked_tier_count,
    share_of_locked_quotes_pct,
    avg_locked_net_payable_inr,
    avg_realized_margin_pct
FROM vw_qn_tier_conversion_rates
ORDER BY locked_tier_count DESC, tier_code ASC;

-- Analytical Query B: INR 199 doorstep inspection fee protection summary on deferred/rejected bundles
SELECT
    status,
    COUNT(*) AS bundle_count,
    SUM(booking_fee_inr) AS total_booking_fee_inr,
    SUM(final_payable_inr) AS total_protected_inspection_revenue_inr
FROM qn_package_bundles
WHERE status IN ('DEFERRED_INSPECTION_ONLY', 'REJECTED')
GROUP BY status;
