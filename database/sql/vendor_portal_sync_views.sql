-- FIXCONNECT Vendor Portal Inventory & 3-Way Match Variance Views

CREATE VIEW IF NOT EXISTS vw_vendor_inventory_health AS
SELECT
    vendor_name,
    device_category,
    COUNT(id) AS active_sku_count,
    SUM(available_qty) AS total_units_in_stock,
    ROUND(AVG(lead_time_days), 1) AS avg_lead_days
FROM vps_vendor_catalog_items
WHERE is_active = 1
GROUP BY vendor_name, device_category;

CREATE VIEW IF NOT EXISTS vw_three_way_hold_queue AS
SELECT
    match_status,
    COUNT(id) AS invoice_count,
    ROUND(SUM(ABS(variance_inr)), 2) AS total_variance_inr
FROM vps_three_way_matches
GROUP BY match_status;
