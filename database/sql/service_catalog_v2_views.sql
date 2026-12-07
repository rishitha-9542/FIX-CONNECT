-- FIXCONNECT Service Catalog v2 & Bundle Savings Views

CREATE VIEW IF NOT EXISTS vw_catalog_bundle_uptake AS
SELECT
    b.bundle_code,
    b.season_tag,
    COUNT(o.id) AS orders_count,
    ROUND(SUM(o.net_payable_inr), 2) AS gross_revenue_inr
FROM cat_seasonal_bundles b
LEFT JOIN cat_bundle_quotes o ON o.bundle_id = b.id
GROUP BY b.bundle_code, b.season_tag;
