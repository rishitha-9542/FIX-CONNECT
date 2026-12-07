"""
FIXCONNECT - SLA Escalation & Compliance Calculation Engine
Pure deterministic logic for:
1. Multi-tier threshold ladder validation (`warn < breach < critical`) and evaluation
2. Rule scope specificity ranking (`city_scope` & `appliance_category_scope`)
3. Cooldown deduplication with severity tier-upgrade bypass
4. Target channel routing and Decimal auto-voucher calculation
5. State transition, waiver eligibility, and waiver rollback verification
6. SLA compliance percentage & liability analytics
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import math
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from backend.domains.sla_automation.models import (
    ESCALATION_TARGET_ROLES,
    TARGET_CHANNELS,
    TIER_LEVELS,
)


class SlaAutomationError(Exception):
    """Typed domain exception for SLA automation validation, conflict, and state errors."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


TIER_SEVERITY_RANK: Dict[str, int] = {
    'L1_WARN': 1,
    'L2_BREACH': 2,
    'L3_CRITICAL_PAGE': 3,
}

ROLE_CHANNEL_MATRIX: Dict[Tuple[str, str], str] = {
    ('L1_WARN', 'HUB_SUPERVISOR'): 'HUB_ALERT',
    ('L1_WARN', 'OPS_MANAGER'): 'HUB_ALERT',
    ('L1_WARN', 'ONCALL_LEAD'): 'WEBHOOK',
    ('L1_WARN', 'DIRECTOR'): 'WEBHOOK',
    ('L2_BREACH', 'HUB_SUPERVISOR'): 'HUB_ALERT',
    ('L2_BREACH', 'OPS_MANAGER'): 'WEBHOOK',
    ('L2_BREACH', 'ONCALL_LEAD'): 'ONCALL_PAGER',
    ('L2_BREACH', 'DIRECTOR'): 'EXEC_SMS',
    ('L3_CRITICAL_PAGE', 'HUB_SUPERVISOR'): 'ONCALL_PAGER',
    ('L3_CRITICAL_PAGE', 'OPS_MANAGER'): 'ONCALL_PAGER',
    ('L3_CRITICAL_PAGE', 'ONCALL_LEAD'): 'ONCALL_PAGER',
    ('L3_CRITICAL_PAGE', 'DIRECTOR'): 'EXEC_SMS',
}

ALLOWED_STATUS_TRANSITIONS: Dict[str, Tuple[str, ...]] = {
    'OPEN': ('ACKNOWLEDGED', 'RESOLVED', 'WAIVED'),
    'ACKNOWLEDGED': ('RESOLVED', 'WAIVED'),
    'RESOLVED': (),
    'WAIVED': (),  # Only reverts via explicit waiver rollback
}

DEFAULT_MAX_ROLLBACK_HOURS = 72


def _normalize_utc_naive(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def validate_threshold_ladder(
    warn_threshold: Any,
    breach_threshold: Any,
    critical_threshold: Any,
) -> Tuple[float, float, float]:
    """
    Validates that all three SLA thresholds are finite non-negative numbers
    strictly ordered as: 0 <= warn_threshold < breach_threshold < critical_threshold.
    """
    parsed: List[float] = []
    for label, raw in (
        ('warn_threshold', warn_threshold),
        ('breach_threshold', breach_threshold),
        ('critical_threshold', critical_threshold),
    ):
        try:
            val = float(raw)
        except (TypeError, ValueError):
            raise SlaAutomationError(f"{label} must be a valid number")
        if not math.isfinite(val) or val < 0:
            raise SlaAutomationError(f"{label} must be a finite number >= 0")
        parsed.append(val)

    warn_val, breach_val, critical_val = parsed
    if not (warn_val < breach_val < critical_val):
        raise SlaAutomationError(
            "Threshold ladder must satisfy warn_threshold < breach_threshold < critical_threshold"
        )
    return warn_val, breach_val, critical_val


def evaluate_thresholds(
    observed_value: Any,
    warn_threshold: float,
    breach_threshold: float,
    critical_threshold: float,
) -> Dict[str, Any]:
    """
    Deterministically evaluates an observed metric value against a validated threshold ladder.
    Returns evaluation metadata including `tier_triggered` (`None` if within SLA).
    """
    try:
        observed = float(observed_value)
    except (TypeError, ValueError):
        raise SlaAutomationError("observed_value must be a valid number")
    if not math.isfinite(observed) or observed < 0:
        raise SlaAutomationError("observed_value must be a finite number >= 0")

    warn_v, breach_v, crit_v = validate_threshold_ladder(
        warn_threshold,
        breach_threshold,
        critical_threshold,
    )

    if observed >= crit_v:
        tier = 'L3_CRITICAL_PAGE'
        matched_threshold = crit_v
    elif observed >= breach_v:
        tier = 'L2_BREACH'
        matched_threshold = breach_v
    elif observed >= warn_v:
        tier = 'L1_WARN'
        matched_threshold = warn_v
    else:
        tier = None
        matched_threshold = None

    utilization_pct = round((observed / breach_v) * 100.0, 2) if breach_v > 0 else 0.0
    excess_over_threshold = (
        round(observed - matched_threshold, 4) if matched_threshold is not None else 0.0
    )

    return {
        'observed_value': observed,
        'tier_triggered': tier,
        'severity_rank': TIER_SEVERITY_RANK.get(tier, 0) if tier else 0,
        'breached': tier is not None,
        'matched_threshold': matched_threshold,
        'excess_over_threshold': excess_over_threshold,
        'breach_utilization_pct': utilization_pct,
    }


def resolve_target_channel(
    tier_triggered: str,
    escalation_target_role: str,
    explicit_channel: Optional[str] = None,
) -> str:
    """
    Resolves dispatch notification channel from `(tier_triggered, escalation_target_role)`,
    or validates an explicit channel override.
    """
    if tier_triggered not in TIER_LEVELS:
        raise SlaAutomationError(f"Unsupported tier_triggered '{tier_triggered}'")
    if escalation_target_role not in ESCALATION_TARGET_ROLES:
        raise SlaAutomationError(f"Unsupported escalation_target_role '{escalation_target_role}'")

    if explicit_channel is not None and str(explicit_channel).strip():
        chan = str(explicit_channel).strip().upper()
        if chan not in TARGET_CHANNELS:
            raise SlaAutomationError(f"target_channel must be one of {TARGET_CHANNELS}")
        return chan

    return ROLE_CHANNEL_MATRIX[(tier_triggered, escalation_target_role)]


def compute_auto_voucher_inr(base_voucher_inr: Any, tier_triggered: Optional[str]) -> Decimal:
    """
    Computes deterministic customer compensation voucher amount in INR using Decimal math:
    - Within SLA or L1_WARN: 0.00 (warnings alert ops without disbursing voucher)
    - L2_BREACH: 1.00x base auto_voucher_inr
    - L3_CRITICAL_PAGE: 1.50x base auto_voucher_inr (rounded half-up to 2 decimal places)
    """
    if not tier_triggered or tier_triggered == 'L1_WARN':
        return Decimal('0.00')
    if tier_triggered not in TIER_LEVELS:
        raise SlaAutomationError(f"Unsupported tier_triggered '{tier_triggered}'")

    try:
        base = Decimal(str(base_voucher_inr if base_voucher_inr is not None else '0'))
    except (InvalidOperation, TypeError, ValueError):
        raise SlaAutomationError("Invalid auto_voucher_inr decimal value")

    if base <= Decimal('0.00'):
        return Decimal('0.00')

    multiplier = Decimal('1.5') if tier_triggered == 'L3_CRITICAL_PAGE' else Decimal('1.0')
    return (base * multiplier).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def select_best_matching_rule(
    rules: Sequence[Any],
    metric_type: str,
    city: Optional[str] = None,
    appliance_category: Optional[str] = None,
) -> Optional[Any]:
    """
    Selects the highest-specificity active rule for `(metric_type, city, appliance_category)`.
    Specificity score: exact city (+2), exact appliance category (+2).
    Tie-breaker: stricter (lower) breach_threshold, then lowest rule id.
    """
    norm_metric = str(metric_type or '').strip().upper()
    norm_city = str(city or '').strip().upper()
    norm_cat = str(appliance_category or '').strip().upper()

    candidates: List[Tuple[int, float, int, Any]] = []
    for rule in rules:
        if not getattr(rule, 'active', False):
            continue
        if str(getattr(rule, 'metric_type', '')).upper() != norm_metric:
            continue

        r_city = str(getattr(rule, 'city_scope', 'ALL') or 'ALL').strip().upper()
        r_cat = str(getattr(rule, 'appliance_category_scope', 'ALL') or 'ALL').strip().upper()

        city_match = (r_city == 'ALL') or (bool(norm_city) and r_city == norm_city)
        cat_match = (r_cat == 'ALL') or (bool(norm_cat) and r_cat == norm_cat)
        if not (city_match and cat_match):
            continue

        specificity = (2 if (r_city != 'ALL' and r_city == norm_city) else 0) + (
            2 if (r_cat != 'ALL' and r_cat == norm_cat) else 0
        )
        breach_val = float(getattr(rule, 'breach_threshold', 0.0))
        rule_id = int(getattr(rule, 'id', 0) or 0)
        candidates.append((-specificity, breach_val, rule_id, rule))

    if not candidates:
        return None
    candidates.sort(key=lambda item: (item[0], item[1], item[2]))
    return candidates[0][3]


def evaluate_cooldown_dedup(
    recent_events: Sequence[Any],
    new_tier: str,
    cooldown_minutes: int,
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """
    Checks whether a new escalation event should be deduplicated inside the cooldown window.
    Rules:
    - Resolved or waived events do not suppress new escalations.
    - Events older than `cooldown_minutes` do not suppress new escalations.
    - A strictly higher severity tier (`L1_WARN` -> `L2_BREACH` or `L3_CRITICAL_PAGE`)
      bypasses cooldown so worsening incidents escalate immediately.
    """
    if new_tier not in TIER_SEVERITY_RANK:
        raise SlaAutomationError(f"Unsupported tier_triggered '{new_tier}'")

    ref_now = _normalize_utc_naive(now) or _normalize_utc_naive(datetime.now(timezone.utc))
    cooldown_mins = max(1, int(cooldown_minutes or 30))
    cutoff = ref_now - timedelta(minutes=cooldown_mins)
    new_rank = TIER_SEVERITY_RANK[new_tier]

    active_in_window: List[Any] = []
    for ev in recent_events:
        status = str(getattr(ev, 'status', '')).upper()
        if status in ('RESOLVED', 'WAIVED'):
            continue
        triggered_at = _normalize_utc_naive(getattr(ev, 'triggered_at', None))
        if triggered_at is None or triggered_at < cutoff:
            continue
        active_in_window.append(ev)

    if not active_in_window:
        return {
            'deduplicated': False,
            'tier_upgraded': False,
            'existing_event': None,
            'cooldown_remaining_seconds': 0,
        }

    # Examine most recent active event in window
    active_in_window.sort(
        key=lambda e: _normalize_utc_naive(getattr(e, 'triggered_at', None)) or datetime.min,
        reverse=True,
    )
    latest = active_in_window[0]
    latest_tier = str(getattr(latest, 'tier_triggered', 'L1_WARN')).upper()
    latest_rank = TIER_SEVERITY_RANK.get(latest_tier, 0)

    if new_rank > latest_rank:
        return {
            'deduplicated': False,
            'tier_upgraded': True,
            'existing_event': latest,
            'cooldown_remaining_seconds': 0,
        }

    latest_ts = _normalize_utc_naive(getattr(latest, 'triggered_at', None)) or ref_now
    expires_at = latest_ts + timedelta(minutes=cooldown_mins)
    remaining = max(0, int((expires_at - ref_now).total_seconds()))
    return {
        'deduplicated': True,
        'tier_upgraded': False,
        'existing_event': latest,
        'cooldown_remaining_seconds': remaining,
    }


def validate_status_transition(current_status: str, target_status: str) -> None:
    """Validates state machine transitions for SlaEscalationEvent."""
    curr = str(current_status or '').upper()
    nxt = str(target_status or '').upper()
    allowed = ALLOWED_STATUS_TRANSITIONS.get(curr, ())
    if nxt not in allowed:
        raise SlaAutomationError(
            f"Cannot transition escalation from '{curr}' to '{nxt}'",
            status_code=409,
        )


def check_waiver_eligibility(escalation_status: str, existing_waiver: Optional[Any]) -> None:
    """Verifies that an escalation can receive a breach waiver."""
    status = str(escalation_status or '').upper()
    if status == 'RESOLVED':
        raise SlaAutomationError(
            "Resolved escalations cannot be waived",
            status_code=409,
        )
    if status == 'WAIVED':
        raise SlaAutomationError(
            "Escalation is already waived",
            status_code=409,
        )
    if existing_waiver is not None and not bool(getattr(existing_waiver, 'rolled_back', False)):
        raise SlaAutomationError(
            "An active waiver already exists for this escalation",
            status_code=409,
        )


def check_waiver_rollback_eligibility(
    escalation_status: str,
    waiver: Optional[Any],
    now: Optional[datetime] = None,
    max_rollback_hours: int = DEFAULT_MAX_ROLLBACK_HOURS,
) -> str:
    """
    Verifies whether a breach waiver can be rolled back and returns the prior status
    (`OPEN` or `ACKNOWLEDGED`) to restore on the escalation event.
    """
    if waiver is None:
        raise SlaAutomationError("Waiver record not found", status_code=404)
    if bool(getattr(waiver, 'rolled_back', False)):
        raise SlaAutomationError("Waiver has already been rolled back", status_code=409)
    if str(escalation_status or '').upper() != 'WAIVED':
        raise SlaAutomationError(
            "Only WAIVED escalations can undergo waiver rollback",
            status_code=409,
        )

    ref_now = _normalize_utc_naive(now) or _normalize_utc_naive(datetime.now(timezone.utc))
    approved_at = _normalize_utc_naive(getattr(waiver, 'approved_at', None))
    if approved_at is not None and max_rollback_hours > 0:
        elapsed = ref_now - approved_at
        if elapsed > timedelta(hours=int(max_rollback_hours)):
            raise SlaAutomationError(
                f"Waiver rollback window ({max_rollback_hours}h) has expired",
                status_code=409,
            )

    prior = str(getattr(waiver, 'prior_status', 'OPEN') or 'OPEN').upper()
    return prior if prior in ('OPEN', 'ACKNOWLEDGED') else 'OPEN'


def calculate_sla_compliance(
    events: Iterable[Any],
    total_evaluations: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Calculates SLA compliance percentage and breakdown across escalation events.
    - `L1_WARN` events are tracked as warnings and do not count as SLA breaches.
    - `WAIVED` events are excused and excluded from effective breaches & voucher liability.
    - Effective breaches = non-WAIVED events in `L2_BREACH` or `L3_CRITICAL_PAGE`.
    """
    event_list = list(events)
    total_events = len(event_list)

    tier_counts: Dict[str, int] = {t: 0 for t in TIER_LEVELS}
    status_counts: Dict[str, int] = {'OPEN': 0, 'ACKNOWLEDGED': 0, 'RESOLVED': 0, 'WAIVED': 0}

    effective_breaches = 0
    waived_breaches = 0
    active_open_count = 0
    voucher_liability = Decimal('0.00')

    for ev in event_list:
        tier = str(getattr(ev, 'tier_triggered', '')).upper()
        status = str(getattr(ev, 'status', 'OPEN')).upper()
        if tier in tier_counts:
            tier_counts[tier] += 1
        if status in status_counts:
            status_counts[status] += 1

        if status in ('OPEN', 'ACKNOWLEDGED'):
            active_open_count += 1

        is_breach_tier = tier in ('L2_BREACH', 'L3_CRITICAL_PAGE')
        if status == 'WAIVED':
            if is_breach_tier:
                waived_breaches += 1
        else:
            if is_breach_tier:
                effective_breaches += 1
            raw_v = getattr(ev, 'auto_voucher_issued_inr', Decimal('0.00')) or Decimal('0.00')
            voucher_liability += Decimal(str(raw_v))

    if total_evaluations is not None:
        if int(total_evaluations) < total_events:
            raise SlaAutomationError("total_evaluations cannot be less than recorded event count")
        denominator = int(total_evaluations)
    else:
        denominator = total_events

    if denominator == 0:
        compliance_pct = 100.0
    else:
        raw_pct = ((denominator - effective_breaches) / denominator) * 100.0
        compliance_pct = round(max(0.0, min(100.0, raw_pct)), 2)

    return {
        'total_evaluations': denominator,
        'total_escalation_events': total_events,
        'effective_breaches': effective_breaches,
        'waived_breaches': waived_breaches,
        'active_escalations': active_open_count,
        'compliance_pct': compliance_pct,
        'voucher_liability_inr': float(voucher_liability.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)),
        'by_tier': tier_counts,
        'by_status': status_counts,
    }
