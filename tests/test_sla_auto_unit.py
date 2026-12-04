"""
Unit tests for SLA Automation Escalation Engine:
- Threshold ladder validation (warn < breach < critical)
- Deterministic multi-tier threshold evaluator
- Target channel routing & Decimal auto-voucher calculation
- Rule scope specificity matching
- Cooldown deduplication with tier-upgrade bypass
- State transitions & waiver rollback eligibility checks
- SLA compliance % calculator
"""

from datetime import datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

from backend.domains.sla_automation.escalation_engine import (
    SlaAutomationError,
    calculate_sla_compliance,
    check_waiver_eligibility,
    check_waiver_rollback_eligibility,
    compute_auto_voucher_inr,
    evaluate_cooldown_dedup,
    evaluate_thresholds,
    resolve_target_channel,
    select_best_matching_rule,
    validate_status_transition,
    validate_threshold_ladder,
)


def test_threshold_ladder_validation():
    assert validate_threshold_ladder(10, 20, 35) == (10.0, 20.0, 35.0)
    assert validate_threshold_ladder(0, 5.5, 12.0) == (0.0, 5.5, 12.0)

    for bad in (
        (20, 20, 30),
        (25, 20, 30),
        (10, 30, 30),
        (10, 35, 30),
        (-1, 10, 20),
        ("abc", 10, 20),
        (float("nan"), 10, 20),
    ):
        with pytest.raises(SlaAutomationError):
            validate_threshold_ladder(*bad)


def test_deterministic_multi_tier_threshold_evaluation():
    below = evaluate_thresholds(9.9, 10, 20, 35)
    assert below["breached"] is False
    assert below["tier_triggered"] is None
    assert below["severity_rank"] == 0

    l1 = evaluate_thresholds(10.0, 10, 20, 35)
    assert l1["breached"] is True
    assert l1["tier_triggered"] == "L1_WARN"
    assert l1["matched_threshold"] == 10.0

    l2 = evaluate_thresholds(20.0, 10, 20, 35)
    assert l2["tier_triggered"] == "L2_BREACH"
    assert l2["breach_utilization_pct"] == 100.0

    l3 = evaluate_thresholds(40.0, 10, 20, 35)
    assert l3["tier_triggered"] == "L3_CRITICAL_PAGE"
    assert l3["excess_over_threshold"] == 5.0


def test_target_channel_routing_and_decimal_vouchers():
    assert resolve_target_channel("L1_WARN", "HUB_SUPERVISOR") == "HUB_ALERT"
    assert resolve_target_channel("L2_BREACH", "OPS_MANAGER") == "WEBHOOK"
    assert resolve_target_channel("L2_BREACH", "ONCALL_LEAD") == "ONCALL_PAGER"
    assert resolve_target_channel("L3_CRITICAL_PAGE", "DIRECTOR") == "EXEC_SMS"
    assert resolve_target_channel("L1_WARN", "HUB_SUPERVISOR", "WEBHOOK") == "WEBHOOK"

    with pytest.raises(SlaAutomationError):
        resolve_target_channel("L1_WARN", "HUB_SUPERVISOR", "SLACK")

    assert compute_auto_voucher_inr(Decimal("75.00"), "L1_WARN") == Decimal("0.00")
    assert compute_auto_voucher_inr(Decimal("75.00"), "L2_BREACH") == Decimal("75.00")
    assert compute_auto_voucher_inr(Decimal("75.55"), "L3_CRITICAL_PAGE") == Decimal("113.33")


def test_rule_scope_specificity_selection():
    rules = [
        SimpleNamespace(
            id=1,
            metric_type="ARRIVAL_DELAY_MIN",
            city_scope="ALL",
            appliance_category_scope="ALL",
            breach_threshold=30.0,
            active=True,
        ),
        SimpleNamespace(
            id=2,
            metric_type="ARRIVAL_DELAY_MIN",
            city_scope="Vijayawada",
            appliance_category_scope="ALL",
            breach_threshold=25.0,
            active=True,
        ),
        SimpleNamespace(
            id=3,
            metric_type="ARRIVAL_DELAY_MIN",
            city_scope="Vijayawada",
            appliance_category_scope="AC",
            breach_threshold=20.0,
            active=True,
        ),
        SimpleNamespace(
            id=4,
            metric_type="ARRIVAL_DELAY_MIN",
            city_scope="Vijayawada",
            appliance_category_scope="AC",
            breach_threshold=10.0,
            active=False,
        ),
    ]
    exact = select_best_matching_rule(rules, "ARRIVAL_DELAY_MIN", "Vijayawada", "AC")
    assert exact.id == 3

    city_only = select_best_matching_rule(rules, "ARRIVAL_DELAY_MIN", "Vijayawada", "Fridge")
    assert city_only.id == 2

    fallback = select_best_matching_rule(rules, "ARRIVAL_DELAY_MIN", "Hyderabad", "Fridge")
    assert fallback.id == 1


def test_cooldown_deduplication_and_tier_upgrade_bypass():
    now = datetime(2026, 12, 4, 12, 0, 0)
    recent_warn = SimpleNamespace(
        escalation_ref="ESC-101",
        tier_triggered="L1_WARN",
        status="OPEN",
        triggered_at=now - timedelta(minutes=10),
    )

    # Same tier within 30m cooldown -> deduplicated
    same_tier = evaluate_cooldown_dedup([recent_warn], "L1_WARN", cooldown_minutes=30, now=now)
    assert same_tier["deduplicated"] is True
    assert same_tier["cooldown_remaining_seconds"] == 1200

    # Higher tier within cooldown -> bypasses cooldown as tier upgrade
    upgrade = evaluate_cooldown_dedup([recent_warn], "L2_BREACH", cooldown_minutes=30, now=now)
    assert upgrade["deduplicated"] is False
    assert upgrade["tier_upgraded"] is True

    # Resolved event does not suppress new escalation
    resolved_breach = SimpleNamespace(
        escalation_ref="ESC-102",
        tier_triggered="L2_BREACH",
        status="RESOLVED",
        triggered_at=now - timedelta(minutes=5),
    )
    after_resolve = evaluate_cooldown_dedup([resolved_breach], "L2_BREACH", cooldown_minutes=30, now=now)
    assert after_resolve["deduplicated"] is False

    # Expired cooldown allows new escalation
    old_breach = SimpleNamespace(
        escalation_ref="ESC-103",
        tier_triggered="L2_BREACH",
        status="OPEN",
        triggered_at=now - timedelta(minutes=45),
    )
    expired = evaluate_cooldown_dedup([old_breach], "L2_BREACH", cooldown_minutes=30, now=now)
    assert expired["deduplicated"] is False


def test_waiver_eligibility_and_rollback_checks():
    validate_status_transition("OPEN", "ACKNOWLEDGED")
    validate_status_transition("ACKNOWLEDGED", "RESOLVED")
    with pytest.raises(SlaAutomationError):
        validate_status_transition("RESOLVED", "OPEN")

    with pytest.raises(SlaAutomationError):
        check_waiver_eligibility("RESOLVED", None)
    with pytest.raises(SlaAutomationError):
        check_waiver_eligibility("WAIVED", None)

    now = datetime(2026, 12, 4, 12, 0, 0)
    active_waiver = SimpleNamespace(
        rolled_back=False,
        prior_status="ACKNOWLEDGED",
        approved_at=now - timedelta(hours=2),
    )
    assert check_waiver_rollback_eligibility("WAIVED", active_waiver, now=now) == "ACKNOWLEDGED"

    expired_waiver = SimpleNamespace(
        rolled_back=False,
        prior_status="OPEN",
        approved_at=now - timedelta(hours=80),
    )
    with pytest.raises(SlaAutomationError, match="expired"):
        check_waiver_rollback_eligibility("WAIVED", expired_waiver, now=now, max_rollback_hours=72)

    already_rolled = SimpleNamespace(rolled_back=True, prior_status="OPEN", approved_at=now)
    with pytest.raises(SlaAutomationError, match="already been rolled back"):
        check_waiver_rollback_eligibility("WAIVED", already_rolled, now=now)


def test_sla_compliance_calculator_with_waiver_impact():
    events = [
        SimpleNamespace(tier_triggered="L1_WARN", status="OPEN", auto_voucher_issued_inr=Decimal("0.00")),
        SimpleNamespace(tier_triggered="L2_BREACH", status="OPEN", auto_voucher_issued_inr=Decimal("100.00")),
        SimpleNamespace(tier_triggered="L3_CRITICAL_PAGE", status="WAIVED", auto_voucher_issued_inr=Decimal("150.00")),
        SimpleNamespace(tier_triggered="L2_BREACH", status="RESOLVED", auto_voucher_issued_inr=Decimal("100.00")),
    ]
    summary = calculate_sla_compliance(events, total_evaluations=10)
    # Effective breaches = 2 (1 OPEN L2 + 1 RESOLVED L2; L1_WARN and WAIVED L3 excluded)
    assert summary["effective_breaches"] == 2
    assert summary["waived_breaches"] == 1
    assert summary["compliance_pct"] == 80.0
    assert summary["voucher_liability_inr"] == 200.0

    # Simulate waiver rollback (WAIVED -> OPEN)
    events[2].status = "OPEN"
    after_rollback = calculate_sla_compliance(events, total_evaluations=10)
    assert after_rollback["effective_breaches"] == 3
    assert after_rollback["waived_breaches"] == 0
    assert after_rollback["compliance_pct"] == 70.0
    assert after_rollback["voucher_liability_inr"] == 350.0
