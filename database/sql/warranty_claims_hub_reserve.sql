-- ============================================================================
-- FIXCONNECT - Domain 30: Warranty Claims Hub & Reserve Arbitration Analytics Views
-- Target RDBMS: MySQL 8.0+ / SQLite 3.35+
-- ============================================================================

-- 1. Category Repeat-Claim Rate, Zero-Fee Audit & Defect Cluster Summary
DROP VIEW IF EXISTS v_wc_category_repeat_claim_rate;
CREATE VIEW v_wc_category_repeat_claim_rate AS
SELECT
    d.appliance_category,
    COUNT(d.id) AS total_revisit_dispatches,
    SUM(CASE WHEN d.dispatch_status = 'COMPLETED' THEN 1 ELSE 0 END) AS completed_revisits,
    SUM(CASE WHEN d.dispatch_status IN ('SCHEDULED', 'EN_ROUTE', 'IN_PROGRESS') THEN 1 ELSE 0 END) AS active_revisits,
    ROUND(AVG(d.days_since_repair), 2) AS avg_days_since_repair,
    ROUND(SUM(d.estimated_revisit_cost_inr), 2) AS total_revisit_cost_inr,
    SUM(CASE WHEN d.inspection_fee_inr = 0 AND d.labor_fee_inr = 0 THEN 0 ELSE 1 END) AS zero_fee_violations,
    ROUND(
        100.0 * SUM(CASE WHEN d.fault_party = 'TECHNICIAN_WORKMANSHIP' THEN 1 ELSE 0 END)
        / NULLIF(COUNT(d.id), 0),
        2
    ) AS workmanship_fault_pct,
    ROUND(
        100.0 * SUM(CASE WHEN d.fault_party = 'OEM_SPARE_PART' THEN 1 ELSE 0 END)
        / NULLIF(COUNT(d.id), 0),
        2
    ) AS oem_fault_pct
FROM wc_revisit_dispatches d
GROUP BY d.appliance_category;

-- 2. Warranty Reserve Pool Solvency Ratio & Free Headroom
DROP VIEW IF EXISTS v_wc_reserve_solvency_ratio;
CREATE VIEW v_wc_reserve_solvency_ratio AS
SELECT
    p.id AS pool_id,
    p.pool_code,
    p.period_month,
    p.appliance_category,
    p.opening_balance_inr,
    p.total_topped_up_inr,
    p.total_drawn_down_inr,
    p.current_balance_inr,
    p.committed_liability_inr,
    ROUND(p.current_balance_inr - p.committed_liability_inr, 2) AS net_free_balance_inr,
    p.minimum_solvency_floor_inr,
    ROUND(
        p.current_balance_inr / NULLIF(p.minimum_solvency_floor_inr, 0),
        4
    ) AS solvency_ratio,
    p.solvency_status
FROM wc_reserve_pools p;

-- 3. Technician Rework Chargeback Standings & Appeal Outcomes
DROP VIEW IF EXISTS v_wc_technician_rework_standings;
CREATE VIEW v_wc_technician_rework_standings AS
SELECT
    c.technician_id,
    COUNT(c.id) AS total_chargebacks,
    SUM(CASE WHEN c.status = 'ASSESSED' THEN 1 ELSE 0 END) AS assessed_count,
    SUM(CASE WHEN c.status = 'APPEALED' THEN 1 ELSE 0 END) AS appealed_count,
    SUM(CASE WHEN c.status = 'WAIVED' THEN 1 ELSE 0 END) AS waived_count,
    SUM(CASE WHEN c.status = 'UPHELD' THEN 1 ELSE 0 END) AS upheld_count,
    SUM(CASE WHEN c.status = 'PARTIAL_ADJUSTED' THEN 1 ELSE 0 END) AS partial_adjusted_count,
    SUM(CASE WHEN c.status = 'SETTLED' THEN 1 ELSE 0 END) AS settled_count,
    ROUND(AVG(c.liability_ratio_pct), 2) AS avg_liability_ratio_pct,
    ROUND(SUM(c.chargeback_amount_inr), 2) AS total_assessed_inr,
    ROUND(SUM(COALESCE(c.adjudicated_amount_inr, c.chargeback_amount_inr)), 2) AS total_effective_chargeback_inr
FROM wc_rework_chargebacks c
GROUP BY c.technician_id;
