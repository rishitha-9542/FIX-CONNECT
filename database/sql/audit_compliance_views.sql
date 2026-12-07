-- FIXCONNECT Privacy Compliance & DSAR Fulfillment Views

CREATE VIEW IF NOT EXISTS vw_dsar_queue_summary AS
SELECT
    request_type,
    status,
    COUNT(id) AS request_count
FROM aud_dsar_requests
GROUP BY request_type, status;
