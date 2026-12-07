-- FIXCONNECT Appliance Reconditioning Margin & Grade Views

CREATE VIEW IF NOT EXISTS vw_reconditioning_margin_summary AS
SELECT
    u.device_category,
    u.grade,
    COUNT(l.id) AS listing_count,
    ROUND(AVG(l.margin_pct), 2) AS avg_margin_pct
FROM drc_resale_listings l
JOIN drc_intake_units u ON u.id = l.unit_id
GROUP BY u.device_category, u.grade;
