-- FixConnect Eco E-Waste Impact Summary View
CREATE OR REPLACE VIEW vw_eco_ewaste_impact AS
SELECT
    p.id AS pickup_id,
    p.pickup_ref,
    p.customer_id,
    p.appliance_category,
    p.pickup_status,
    COALESCE(m.actual_weight_kg, p.estimated_weight_kg) AS recycled_weight_kg,
    COALESCE(g.credits_inr, 0.0) AS credits_inr
FROM eco_pickup_requests p
LEFT JOIN eco_recycler_manifests m ON m.pickup_id = p.id
LEFT JOIN eco_green_credits g ON g.pickup_id = p.id;
