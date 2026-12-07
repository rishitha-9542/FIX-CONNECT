-- FIXCONNECT Dynamic Pricing & Zone Surge Cap Analytical Views

CREATE VIEW IF NOT EXISTS vw_zone_pricing_elasticity AS
SELECT
    zone_code,
    device_category,
    COUNT(id) AS simulations_count,
    ROUND(AVG(applied_multiplier), 3) AS avg_multiplier,
    ROUND(AVG(inspection_fee_inr), 2) AS avg_inspection_fee_inr,
    ROUND(AVG(final_estimate_inr), 2) AS avg_final_estimate_inr
FROM dpr_quote_simulations
GROUP BY zone_code, device_category;

CREATE INDEX IF NOT EXISTS ix_dpr_rule_lookup ON dpr_pricing_rules (zone_code, device_category, is_active);
CREATE INDEX IF NOT EXISTS ix_dpr_override_zone ON dpr_surge_overrides (zone_code, is_active);
