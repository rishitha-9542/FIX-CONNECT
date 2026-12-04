"""
FIXCONNECT - SLA Policy Automation & Escalation Service Layer
Orchestrates policy rule CRUD, multi-tier metric evaluation with cooldown deduplication,
SLAMonitorIncident ingestion, escalation triage, breach waivers, waiver rollback, and compliance analytics.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from backend.extensions import db
from backend.models.booking import Booking
from backend.models.ops_monitoring import SLAMonitorIncident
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
)
from backend.domains.sla_automation.models import (
    ESCALATION_STATUSES,
    METRIC_TYPES,
    TIER_LEVELS,
    WAIVER_REASON_CODES,
    SlaBreachWaiver,
    SlaEscalationEvent,
    SlaPolicyRule,
)
from backend.domains.sla_automation.validators import (
    validate_evaluate_payload,
    validate_rollback_payload,
    validate_rule_create_payload,
    validate_rule_update_payload,
    validate_waiver_payload,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _new_ref(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:10].upper()}"


class SlaAutomationService:
    """Service coordinating SLA rules, escalation triggers, waivers, and compliance reporting."""

    @staticmethod
    def _get_rule_or_404(rule_id: int) -> SlaPolicyRule:
        rule = db.session.get(SlaPolicyRule, rule_id)
        if not rule:
            raise SlaAutomationError(f"SLA policy rule #{rule_id} not found", status_code=404)
        return rule

    @staticmethod
    def _get_escalation_or_404(escalation_id: int) -> SlaEscalationEvent:
        ev = db.session.get(SlaEscalationEvent, escalation_id)
        if not ev:
            raise SlaAutomationError(f"SLA escalation #{escalation_id} not found", status_code=404)
        return ev

    @staticmethod
    def create_rule(data: Dict[str, Any], actor_user_id: Optional[int] = None) -> Dict[str, Any]:
        cleaned = validate_rule_create_payload(data)
        existing = SlaPolicyRule.query.filter_by(rule_code=cleaned['rule_code']).first()
        if existing:
            raise SlaAutomationError(
                f"rule_code '{cleaned['rule_code']}' already exists",
                status_code=409,
            )

        rule = SlaPolicyRule(
            rule_code=cleaned['rule_code'],
            name=cleaned['name'],
            metric_type=cleaned['metric_type'],
            city_scope=cleaned['city_scope'],
            appliance_category_scope=cleaned['appliance_category_scope'],
            warn_threshold=cleaned['warn_threshold'],
            breach_threshold=cleaned['breach_threshold'],
            critical_threshold=cleaned['critical_threshold'],
            escalation_target_role=cleaned['escalation_target_role'],
            auto_voucher_inr=cleaned['auto_voucher_inr'],
            cooldown_minutes=cleaned['cooldown_minutes'],
            active=cleaned['active'],
            created_by_user_id=actor_user_id,
        )
        db.session.add(rule)
        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def list_rules(
        metric_type: Optional[str] = None,
        city_scope: Optional[str] = None,
        active: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = SlaPolicyRule.query
        if metric_type:
            mt = str(metric_type).strip().upper()
            if mt not in METRIC_TYPES:
                raise SlaAutomationError(f"Invalid metric_type filter '{metric_type}'")
            query = query.filter_by(metric_type=mt)
        if city_scope:
            cs = str(city_scope).strip()
            query = query.filter(
                db.func.lower(SlaPolicyRule.city_scope) == cs.lower()
            )
        if active is not None and str(active).strip() != '':
            norm = str(active).strip().lower()
            if norm in ('true', '1', 'yes'):
                query = query.filter_by(active=True)
            elif norm in ('false', '0', 'no'):
                query = query.filter_by(active=False)
            else:
                raise SlaAutomationError("active filter must be true or false")

        rows = query.order_by(SlaPolicyRule.created_at.desc(), SlaPolicyRule.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_rule(rule_id: int) -> Dict[str, Any]:
        return SlaAutomationService._get_rule_or_404(rule_id).to_dict()

    @staticmethod
    def update_rule(rule_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        rule = SlaAutomationService._get_rule_or_404(rule_id)
        cleaned = validate_rule_update_payload(data, rule)
        for field, value in cleaned.items():
            setattr(rule, field, value)
        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def toggle_rule(rule_id: int, active: Optional[bool] = None) -> Dict[str, Any]:
        rule = SlaAutomationService._get_rule_or_404(rule_id)
        if active is None:
            rule.active = not bool(rule.active)
        else:
            if not isinstance(active, bool):
                raise SlaAutomationError("active must be a boolean")
            rule.active = active
        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def _enrich_booking_context(
        booking_id: str,
        technician_id: Optional[int],
        city: Optional[str],
        appliance_category: Optional[str],
    ) -> Dict[str, Any]:
        booking = db.session.get(Booking, booking_id)
        if booking is not None:
            if technician_id is None and booking.technician_id is not None:
                technician_id = int(booking.technician_id)
            if not appliance_category and booking.device_category:
                appliance_category = str(booking.device_category).strip()
            if not city and getattr(booking, 'customer', None) is not None:
                city = str(booking.customer.city).strip()
        return {
            'technician_id': technician_id,
            'city': city,
            'appliance_category': appliance_category,
        }

    @staticmethod
    def _resolve_rule_for_evaluation(cleaned: Dict[str, Any]) -> SlaPolicyRule:
        if cleaned['rule_id'] is not None:
            rule = SlaAutomationService._get_rule_or_404(cleaned['rule_id'])
            if not rule.active:
                raise SlaAutomationError(f"SLA policy rule '{rule.rule_code}' is inactive", status_code=409)
            if rule.metric_type != cleaned['metric_type']:
                raise SlaAutomationError(
                    f"Rule '{rule.rule_code}' expects metric_type '{rule.metric_type}'",
                    status_code=400,
                )
            return rule

        if cleaned['rule_code']:
            rule = SlaPolicyRule.query.filter_by(rule_code=cleaned['rule_code']).first()
            if not rule:
                raise SlaAutomationError(
                    f"SLA policy rule '{cleaned['rule_code']}' not found",
                    status_code=404,
                )
            if not rule.active:
                raise SlaAutomationError(f"SLA policy rule '{rule.rule_code}' is inactive", status_code=409)
            if rule.metric_type != cleaned['metric_type']:
                raise SlaAutomationError(
                    f"Rule '{rule.rule_code}' expects metric_type '{rule.metric_type}'",
                    status_code=400,
                )
            return rule

        active_rules = SlaPolicyRule.query.filter_by(
            metric_type=cleaned['metric_type'],
            active=True,
        ).all()
        matched = select_best_matching_rule(
            active_rules,
            metric_type=cleaned['metric_type'],
            city=cleaned['city'],
            appliance_category=cleaned['appliance_category'],
        )
        if not matched:
            raise SlaAutomationError(
                f"No active SLA policy rule matched metric_type '{cleaned['metric_type']}'",
                status_code=404,
            )
        return matched

    @staticmethod
    def evaluate_observation(data: Dict[str, Any], now: Optional[datetime] = None) -> Dict[str, Any]:
        cleaned = validate_evaluate_payload(data)
        ctx = SlaAutomationService._enrich_booking_context(
            booking_id=cleaned['booking_id'],
            technician_id=cleaned['technician_id'],
            city=cleaned['city'],
            appliance_category=cleaned['appliance_category'],
        )
        cleaned['technician_id'] = ctx['technician_id']
        cleaned['city'] = ctx['city']
        cleaned['appliance_category'] = ctx['appliance_category']

        rule = SlaAutomationService._resolve_rule_for_evaluation(cleaned)
        eval_result = evaluate_thresholds(
            observed_value=cleaned['observed_value'],
            warn_threshold=rule.warn_threshold,
            breach_threshold=rule.breach_threshold,
            critical_threshold=rule.critical_threshold,
        )

        if not eval_result['breached']:
            return {
                'breached': False,
                'deduplicated': False,
                'tier_upgraded': False,
                'created_new_event': False,
                'evaluation': eval_result,
                'rule': rule.to_dict(),
                'escalation': None,
            }

        tier = eval_result['tier_triggered']
        recent_events = SlaEscalationEvent.query.filter_by(
            rule_id=rule.id,
            booking_id=cleaned['booking_id'],
        ).order_by(SlaEscalationEvent.triggered_at.desc()).all()

        dedup = evaluate_cooldown_dedup(
            recent_events=recent_events,
            new_tier=tier,
            cooldown_minutes=rule.cooldown_minutes,
            now=now,
        )
        if dedup['deduplicated']:
            return {
                'breached': True,
                'deduplicated': True,
                'tier_upgraded': False,
                'created_new_event': False,
                'cooldown_remaining_seconds': dedup['cooldown_remaining_seconds'],
                'evaluation': eval_result,
                'rule': rule.to_dict(),
                'escalation': dedup['existing_event'].to_dict(),
            }

        channel = resolve_target_channel(
            tier_triggered=tier,
            escalation_target_role=rule.escalation_target_role,
            explicit_channel=cleaned['target_channel'],
        )
        voucher_inr = compute_auto_voucher_inr(rule.auto_voucher_inr, tier)

        event = SlaEscalationEvent(
            escalation_ref=_new_ref('ESC'),
            rule_id=rule.id,
            booking_id=cleaned['booking_id'],
            technician_id=cleaned['technician_id'],
            observed_value=eval_result['observed_value'],
            tier_triggered=tier,
            target_channel=channel,
            status='OPEN',
            auto_voucher_issued_inr=voucher_inr,
            city_snapshot=cleaned['city'],
            appliance_category_snapshot=cleaned['appliance_category'],
            triggered_at=now or _utcnow(),
            notes=cleaned['notes'],
        )
        db.session.add(event)
        db.session.commit()

        return {
            'breached': True,
            'deduplicated': False,
            'tier_upgraded': dedup['tier_upgraded'],
            'created_new_event': True,
            'evaluation': eval_result,
            'rule': rule.to_dict(),
            'escalation': event.to_dict(),
        }

    @staticmethod
    def sync_from_monitor_incidents(limit: int = 50) -> Dict[str, Any]:
        """
        Evaluates persisted SLAMonitorIncident rows against active ARRIVAL_DELAY_MIN rules
        without duplicating SlaMonitorService.record_delay.
        """
        capped_limit = max(1, min(int(limit or 50), 200))
        incidents = (
            SLAMonitorIncident.query
            .filter(SLAMonitorIncident.status != 'RESOLVED')
            .order_by(SLAMonitorIncident.created_at.desc())
            .limit(capped_limit)
            .all()
        )

        active_arrival_rules = SlaPolicyRule.query.filter_by(
            metric_type='ARRIVAL_DELAY_MIN',
            active=True,
        ).all()
        if not active_arrival_rules:
            raise SlaAutomationError(
                "No active ARRIVAL_DELAY_MIN SLA policy rule configured for monitor sync",
                status_code=404,
            )

        created_events: List[Dict[str, Any]] = []
        dedup_count = 0
        within_sla_count = 0

        for inc in incidents:
            outcome = SlaAutomationService.evaluate_observation({
                'metric_type': 'ARRIVAL_DELAY_MIN',
                'booking_id': inc.booking_id,
                'technician_id': inc.technician_id,
                'observed_value': float(inc.delay_minutes or 0),
                'notes': f"Synced from SLAMonitorIncident {inc.id}: {inc.reason or inc.breach_type}",
            })
            if outcome['created_new_event']:
                created_events.append(outcome['escalation'])
            elif outcome['deduplicated']:
                dedup_count += 1
            else:
                within_sla_count += 1

        return {
            'incidents_scanned': len(incidents),
            'escalations_created': len(created_events),
            'deduplicated': dedup_count,
            'within_sla': within_sla_count,
            'events': created_events,
        }

    @staticmethod
    def list_escalations(
        status: Optional[str] = None,
        tier_triggered: Optional[str] = None,
        metric_type: Optional[str] = None,
        booking_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        query = SlaEscalationEvent.query
        if status:
            st = str(status).strip().upper()
            if st not in ESCALATION_STATUSES:
                raise SlaAutomationError(f"Invalid status filter '{status}'")
            query = query.filter_by(status=st)
        if tier_triggered:
            tr = str(tier_triggered).strip().upper()
            if tr not in TIER_LEVELS:
                raise SlaAutomationError(f"Invalid tier_triggered filter '{tier_triggered}'")
            query = query.filter_by(tier_triggered=tr)
        if metric_type:
            mt = str(metric_type).strip().upper()
            if mt not in METRIC_TYPES:
                raise SlaAutomationError(f"Invalid metric_type filter '{metric_type}'")
            query = query.join(SlaPolicyRule).filter(SlaPolicyRule.metric_type == mt)
        if booking_id:
            query = query.filter_by(booking_id=str(booking_id).strip())

        capped = max(1, min(int(limit or 100), 250))
        rows = query.order_by(SlaEscalationEvent.triggered_at.desc(), SlaEscalationEvent.id.desc()).limit(capped).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_escalation(escalation_id: int) -> Dict[str, Any]:
        return SlaAutomationService._get_escalation_or_404(escalation_id).to_dict()

    @staticmethod
    def acknowledge_escalation(
        escalation_id: int,
        actor_user_id: Optional[int],
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        ev = SlaAutomationService._get_escalation_or_404(escalation_id)
        validate_status_transition(ev.status, 'ACKNOWLEDGED')
        ev.status = 'ACKNOWLEDGED'
        ev.acknowledged_by_user_id = actor_user_id
        ev.acknowledged_at = _utcnow()
        if notes and str(notes).strip():
            ev.notes = str(notes).strip()
        db.session.commit()
        return ev.to_dict()

    @staticmethod
    def resolve_escalation(
        escalation_id: int,
        actor_user_id: Optional[int],
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        ev = SlaAutomationService._get_escalation_or_404(escalation_id)
        validate_status_transition(ev.status, 'RESOLVED')
        ev.status = 'RESOLVED'
        if not ev.acknowledged_by_user_id and actor_user_id:
            ev.acknowledged_by_user_id = actor_user_id
        if not ev.acknowledged_at:
            ev.acknowledged_at = _utcnow()
        ev.resolved_at = _utcnow()
        if notes and str(notes).strip():
            ev.notes = str(notes).strip()
        db.session.commit()
        return ev.to_dict()

    @staticmethod
    def apply_waiver(
        escalation_id: int,
        data: Dict[str, Any],
        actor_user_id: Optional[int],
    ) -> Dict[str, Any]:
        ev = SlaAutomationService._get_escalation_or_404(escalation_id)
        check_waiver_eligibility(ev.status, ev.waiver)
        cleaned = validate_waiver_payload(data)

        prior_status = ev.status
        now = _utcnow()

        if ev.waiver is not None and ev.waiver.rolled_back:
            waiver = ev.waiver
            waiver.waiver_ref = _new_ref('WVR')
            waiver.reason_code = cleaned['reason_code']
            waiver.justification = cleaned['justification']
            waiver.prior_status = prior_status
            waiver.rolled_back = False
            waiver.rolled_back_by_user_id = None
            waiver.rolled_back_at = None
            waiver.rollback_reason = None
            waiver.approved_by_user_id = actor_user_id
            waiver.approved_at = now
        else:
            waiver = SlaBreachWaiver(
                waiver_ref=_new_ref('WVR'),
                escalation_id=ev.id,
                reason_code=cleaned['reason_code'],
                justification=cleaned['justification'],
                prior_status=prior_status,
                rolled_back=False,
                approved_by_user_id=actor_user_id,
                approved_at=now,
            )
            db.session.add(waiver)

        ev.status = 'WAIVED'
        db.session.commit()
        return {
            'escalation': ev.to_dict(),
            'waiver': waiver.to_dict(),
        }

    @staticmethod
    def rollback_waiver_by_waiver_id(
        waiver_id: int,
        data: Dict[str, Any],
        actor_user_id: Optional[int],
        now: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        waiver = db.session.get(SlaBreachWaiver, waiver_id)
        if not waiver:
            raise SlaAutomationError(f"Waiver #{waiver_id} not found", status_code=404)
        return SlaAutomationService._execute_waiver_rollback(
            waiver=waiver,
            data=data,
            actor_user_id=actor_user_id,
            now=now,
        )

    @staticmethod
    def rollback_waiver_by_escalation_id(
        escalation_id: int,
        data: Dict[str, Any],
        actor_user_id: Optional[int],
        now: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        ev = SlaAutomationService._get_escalation_or_404(escalation_id)
        return SlaAutomationService._execute_waiver_rollback(
            waiver=ev.waiver,
            data=data,
            actor_user_id=actor_user_id,
            now=now,
        )

    @staticmethod
    def _execute_waiver_rollback(
        waiver: Optional[SlaBreachWaiver],
        data: Dict[str, Any],
        actor_user_id: Optional[int],
        now: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        if waiver is None:
            raise SlaAutomationError("No waiver exists for this escalation", status_code=404)
        ev = waiver.escalation
        restore_status = check_waiver_rollback_eligibility(
            escalation_status=ev.status,
            waiver=waiver,
            now=now,
        )
        cleaned = validate_rollback_payload(data)

        waiver.rolled_back = True
        waiver.rolled_back_by_user_id = actor_user_id
        waiver.rolled_back_at = now or _utcnow()
        waiver.rollback_reason = cleaned['rollback_reason']
        ev.status = restore_status
        db.session.commit()

        return {
            'escalation': ev.to_dict(),
            'waiver': waiver.to_dict(),
            'restored_status': restore_status,
        }

    @staticmethod
    def list_waivers(
        rolled_back: Optional[str] = None,
        reason_code: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = SlaBreachWaiver.query
        if rolled_back is not None and str(rolled_back).strip() != '':
            norm = str(rolled_back).strip().lower()
            if norm in ('true', '1', 'yes'):
                query = query.filter_by(rolled_back=True)
            elif norm in ('false', '0', 'no'):
                query = query.filter_by(rolled_back=False)
            else:
                raise SlaAutomationError("rolled_back filter must be true or false")
        if reason_code:
            rc = str(reason_code).strip().upper()
            if rc not in WAIVER_REASON_CODES:
                raise SlaAutomationError(f"Invalid reason_code filter '{reason_code}'")
            query = query.filter_by(reason_code=rc)

        rows = query.order_by(SlaBreachWaiver.approved_at.desc(), SlaBreachWaiver.id.desc()).all()
        result: List[Dict[str, Any]] = []
        for w in rows:
            item = w.to_dict()
            if w.escalation is not None:
                item['escalation_ref'] = w.escalation.escalation_ref
                item['booking_id'] = w.escalation.booking_id
                item['escalation_status'] = w.escalation.status
                item['tier_triggered'] = w.escalation.tier_triggered
            result.append(item)
        return result

    @staticmethod
    def get_compliance_analytics(
        city: Optional[str] = None,
        metric_type: Optional[str] = None,
        total_evaluations: Optional[int] = None,
    ) -> Dict[str, Any]:
        query = SlaEscalationEvent.query
        if metric_type:
            mt = str(metric_type).strip().upper()
            if mt not in METRIC_TYPES:
                raise SlaAutomationError(f"Invalid metric_type filter '{metric_type}'")
            query = query.join(SlaPolicyRule).filter(SlaPolicyRule.metric_type == mt)
        if city:
            c = str(city).strip().lower()
            query = query.filter(db.func.lower(SlaEscalationEvent.city_snapshot) == c)

        events = query.all()
        compliance = calculate_sla_compliance(events, total_evaluations=total_evaluations)

        total_rules = SlaPolicyRule.query.count()
        active_rules = SlaPolicyRule.query.filter_by(active=True).count()
        active_waivers = SlaBreachWaiver.query.filter_by(rolled_back=False).count()
        rolled_back_waivers = SlaBreachWaiver.query.filter_by(rolled_back=True).count()

        # Read-only correlation with SLAMonitorIncident
        monitor_rows = SLAMonitorIncident.query.all()
        monitor_breached = sum(1 for r in monitor_rows if r.is_sla_breach)
        monitor_open = sum(1 for r in monitor_rows if r.is_sla_breach and r.status != 'RESOLVED')

        return {
            'compliance': compliance,
            'rules_summary': {
                'total_rules': total_rules,
                'active_rules': active_rules,
            },
            'waivers_summary': {
                'active_waivers': active_waivers,
                'rolled_back_waivers': rolled_back_waivers,
            },
            'monitor_incidents_summary': {
                'total_incidents': len(monitor_rows),
                'breach_incidents': monitor_breached,
                'open_breach_incidents': monitor_open,
            },
        }
