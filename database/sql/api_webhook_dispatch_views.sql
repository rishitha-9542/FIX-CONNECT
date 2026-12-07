-- FIXCONNECT Webhook Delivery Health & Dead-Letter Views

CREATE VIEW IF NOT EXISTS vw_webhook_delivery_health AS
SELECT
    event_topic,
    status,
    COUNT(id) AS event_count
FROM whk_delivery_events
GROUP BY event_topic, status;
