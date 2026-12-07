-- FIXCONNECT Domain 35: SRE Resilience & Disaster Recovery Views

CREATE OR REPLACE VIEW v_dr_slo_burn_dashboard AS
SELECT
    slo_code,
    service_name,
    target_availability_pct,
    total_requests,
    failed_requests,
    error_budget_remaining_pct,
    burn_rate,
    status
FROM dr_slo_definitions
ORDER BY burn_rate DESC;

CREATE OR REPLACE VIEW v_dr_circuit_breaker_health AS
SELECT
    subsystem_key,
    state,
    consecutive_failures,
    failure_threshold,
    trip_count,
    last_tripped_at
FROM dr_circuit_breakers
ORDER BY trip_count DESC;

CREATE OR REPLACE VIEW v_dr_backup_rto_audit AS
SELECT
    verification_status,
    COUNT(*) AS run_count,
    ROUND(AVG(restore_duration_sec), 1) AS avg_restore_sec,
    ROUND(SUM(size_mb), 2) AS total_backup_mb
FROM dr_backup_runs
GROUP BY verification_status;
