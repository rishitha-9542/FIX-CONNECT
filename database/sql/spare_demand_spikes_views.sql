-- FIXCONNECT Weather Demand Spike & Emergency PO Views

CREATE VIEW IF NOT EXISTS vw_spike_replenishment_summary AS
SELECT
    w.city_code,
    w.condition_type,
    COUNT(o.id) AS override_count,
    SUM(o.boosted_buffer_qty - o.base_buffer_qty) AS extra_buffer_units
FROM sds_buffer_overrides o
JOIN sds_weather_triggers w ON w.id = o.signal_id
GROUP BY w.city_code, w.condition_type;
