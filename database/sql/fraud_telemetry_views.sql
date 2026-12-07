-- FIXCONNECT Fraud Telemetry & Hold Summary Views

CREATE VIEW IF NOT EXISTS vw_fraud_signal_severity_summary AS
SELECT
    entity_type,
    status,
    COUNT(id) AS signal_count,
    ROUND(AVG(severity_score), 2) AS avg_severity_score
FROM frd_anomaly_signals
GROUP BY entity_type, status;

CREATE INDEX IF NOT EXISTS ix_frd_entity_lookup ON frd_anomaly_signals (entity_type, entity_id, status);
