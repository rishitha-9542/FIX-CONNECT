-- FIXCONNECT Appliance Recall Bulletins & Remedy Views

CREATE VIEW IF NOT EXISTS vw_recall_remedy_progress AS
SELECT
    b.bulletin_code,
    b.manufacturer,
    COUNT(a.id) AS matched_assets,
    SUM(CASE WHEN a.status = 'REMEDIED' THEN 1 ELSE 0 END) AS remedied_count
FROM rec_oem_bulletins b
LEFT JOIN rec_affected_assets a ON a.bulletin_id = b.id
GROUP BY b.bulletin_code, b.manufacturer;
