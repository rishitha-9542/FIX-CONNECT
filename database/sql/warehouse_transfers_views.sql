-- FIXCONNECT Inter-Hub Stock Balance & Transit Discrepancy Views

CREATE VIEW IF NOT EXISTS vw_hub_low_stock_alerts AS
SELECT
    hub_code,
    sku_code,
    qty_on_hand,
    reorder_floor
FROM wht_hub_inventories
WHERE qty_on_hand <= reorder_floor;
