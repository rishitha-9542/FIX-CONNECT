-- ============================================================================
-- FIXCONNECT - Domain 29: Fine-Grained RBAC Matrix & Maker-Checker Governance
-- Governance Views & Operational Security Queries
-- Tables: rg_role_permissions, rg_user_grants, rg_maker_checker_requests,
--         rg_sensitive_audits
-- ============================================================================

-- 1. Elevated Grant Inventory View
-- Lists active (non-revoked, non-expired) user scoped grants, prioritizing
-- emergency breakglass and time-bounded privilege elevations.
CREATE OR REPLACE VIEW vw_rg_elevated_grant_inventory AS
SELECT
    g.id AS grant_id,
    g.grant_ref,
    g.user_id,
    u.email AS user_email,
    u.role AS base_role,
    g.permission_key,
    g.resource_scope,
    g.effect,
    g.elevation_mode,
    g.reason,
    g.granted_by_user_id,
    g.maker_checker_request_id,
    g.starts_at,
    g.expires_at,
    CASE
        WHEN g.elevation_mode = 'EMERGENCY_BREAKGLASS' THEN 1
        WHEN g.elevation_mode = 'TIME_BOUNDED' THEN 2
        ELSE 3
    END AS review_priority,
    g.created_at
FROM rg_user_grants g
LEFT JOIN users u ON u.id = g.user_id
WHERE g.revoked = FALSE
  AND g.starts_at <= CURRENT_TIMESTAMP
  AND (g.expires_at IS NULL OR g.expires_at > CURRENT_TIMESTAMP);


-- 2. Pending Maker-Checker SLA Aging View
-- Tracks open dual-control approval requests, quorum progress, and SLA breach state.
CREATE OR REPLACE VIEW vw_rg_maker_checker_sla_aging AS
SELECT
    r.id AS request_id,
    r.request_ref,
    r.action_type,
    r.permission_key,
    r.resource_scope,
    r.risk_tier,
    r.status,
    r.maker_user_id,
    r.target_user_id,
    r.approvals_count,
    r.required_quorum,
    (r.required_quorum - r.approvals_count) AS remaining_approvals,
    r.sla_deadline_at,
    CASE
        WHEN r.sla_deadline_at < CURRENT_TIMESTAMP THEN 'BREACHED'
        ELSE 'WITHIN_SLA'
    END AS sla_state,
    r.created_at
FROM rg_maker_checker_requests r
WHERE r.status IN ('PENDING', 'PARTIALLY_APPROVED');


-- 3. Denied & Challenged Sensitive Access Anomaly Patterns View
-- Aggregates denied and challenge-required evaluations per actor, permission, and reason.
CREATE OR REPLACE VIEW vw_rg_denied_access_anomalies AS
SELECT
    a.actor_user_id,
    a.actor_role,
    a.permission_key,
    a.resource_scope,
    a.decision,
    a.risk_tier,
    a.reason_code,
    COUNT(*) AS event_count,
    MIN(a.created_at) AS first_seen_at,
    MAX(a.created_at) AS last_seen_at
FROM rg_sensitive_audits a
WHERE a.decision IN ('DENIED', 'CHALLENGE_REQUIRED')
GROUP BY
    a.actor_user_id,
    a.actor_role,
    a.permission_key,
    a.resource_scope,
    a.decision,
    a.risk_tier,
    a.reason_code;


-- ============================================================================
-- Operational Governance Queries
-- ============================================================================

-- Q1: Emergency Breakglass & Expiring Elevation Sweep
SELECT
    grant_ref,
    user_id,
    user_email,
    permission_key,
    resource_scope,
    elevation_mode,
    expires_at
FROM vw_rg_elevated_grant_inventory
WHERE elevation_mode IN ('EMERGENCY_BREAKGLASS', 'TIME_BOUNDED')
ORDER BY review_priority ASC, expires_at ASC;

-- Q2: Critical/High Maker-Checker Requests Nearing or Past SLA Breach
SELECT
    request_ref,
    action_type,
    permission_key,
    risk_tier,
    approvals_count,
    required_quorum,
    sla_state,
    sla_deadline_at
FROM vw_rg_maker_checker_sla_aging
ORDER BY
    CASE sla_state WHEN 'BREACHED' THEN 0 ELSE 1 END,
    sla_deadline_at ASC;

-- Q3: High-Frequency Denied Access Anomaly Detection (>= 3 denials)
SELECT
    actor_user_id,
    actor_role,
    permission_key,
    resource_scope,
    reason_code,
    risk_tier,
    event_count,
    last_seen_at
FROM vw_rg_denied_access_anomalies
WHERE decision = 'DENIED'
  AND event_count >= 3
ORDER BY event_count DESC, last_seen_at DESC;

-- Q4: Dual-Control Matrix Rules Coverage Summary by Role & Risk Tier
SELECT
    role_name,
    risk_tier,
    effect,
    COUNT(*) AS rule_count,
    SUM(CASE WHEN requires_maker_checker = TRUE THEN 1 ELSE 0 END) AS dual_control_count
FROM rg_role_permissions
WHERE active = TRUE
GROUP BY role_name, risk_tier, effect
ORDER BY role_name ASC, risk_tier DESC;
