-- FIXCONNECT COD Cash Float & Reconciliation Views

CREATE VIEW IF NOT EXISTS vw_cod_float_exposure AS
SELECT
    technician_id,
    max_cash_hold_inr,
    current_cash_inr,
    ROUND((current_cash_inr * 100.0) / max_cash_hold_inr, 1) AS utilization_pct,
    dispatch_blocked
FROM cod_float_limits;
