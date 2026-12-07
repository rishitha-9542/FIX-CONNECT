"""
FIXCONNECT - Fraud Telemetry Business Service
"""

import json
import uuid

from backend.domains.fraud_telemetry.models import (
    DeviceFingerprintLedger,
    FraudAnomalySignal,
    FraudPayoutHold,
    VelocityThresholdRule,
)
from backend.domains.fraud_telemetry.risk_engine import compute_composite_risk_score
from backend.domains.fraud_telemetry.validators import (
    VALID_SIGNAL_STATUSES,
    FraudTelemetryError,
    validate_velocity_rule,
)
from backend.extensions import db


class FraudTelemetryService:

    @staticmethod
    def get_overview() -> dict:
        rules = VelocityThresholdRule.query.order_by(VelocityThresholdRule.id.desc()).all()
        signals = FraudAnomalySignal.query.order_by(FraudAnomalySignal.id.desc()).limit(50).all()
        devices = DeviceFingerprintLedger.query.order_by(DeviceFingerprintLedger.id.desc()).limit(50).all()
        holds = FraudPayoutHold.query.order_by(FraudPayoutHold.id.desc()).limit(50).all()

        held_amount = round(sum(float(h.amount_inr) for h in holds if h.status == 'HELD'), 2)
        return {
            'kpis': {
                'active_rules': sum(1 for r in rules if r.is_active),
                'open_signals': sum(1 for s in signals if s.status == 'OPEN'),
                'blocked_devices': sum(1 for d in devices if d.is_blocked),
                'active_payout_holds': sum(1 for h in holds if h.status == 'HELD'),
                'held_amount_inr': held_amount,
            },
            'rules': [r.to_dict() for r in rules],
            'signals': [s.to_dict() for s in signals],
            'devices': [d.to_dict() for d in devices],
            'holds': [h.to_dict() for h in holds],
        }

    @staticmethod
    def create_rule(payload: dict) -> dict:
        data = validate_velocity_rule(payload)
        code = data['rule_code'] or f"FRD-{data['entity_scope'][:3]}-{uuid.uuid4().hex[:5].upper()}"
        if VelocityThresholdRule.query.filter_by(rule_code=code).first():
            raise FraudTelemetryError(f"Rule '{code}' already exists", 409)
        rule = VelocityThresholdRule(
            rule_code=code,
            entity_scope=data['entity_scope'],
            metric_name=data['metric_name'],
            max_events_per_hour=data['max_events_per_hour'],
            risk_weight=data['risk_weight'],
            action_on_breach=data['action_on_breach'],
            is_active=data['is_active'],
        )
        db.session.add(rule)
        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def register_device(fingerprint_hash: str, user_id: int, ip_prefix: str, ua_family: str, block: bool = False) -> dict:
        fp_hash = str(fingerprint_hash or '').strip()
        if len(fp_hash) < 8 or user_id <= 0:
            raise FraudTelemetryError("Valid fingerprint_hash and user_id required", 400)
        dev = DeviceFingerprintLedger.query.filter_by(fingerprint_hash=fp_hash).first()
        if dev:
            dev.seen_count += 1
            dev.is_blocked = bool(block or dev.is_blocked)
            db.session.commit()
            return dev.to_dict()
        dev = DeviceFingerprintLedger(
            fingerprint_hash=fp_hash[:64],
            user_id=user_id,
            ip_prefix=str(ip_prefix or '0.0.0.0/24')[:48],
            user_agent_family=str(ua_family or 'Chrome')[:48],
            is_blocked=bool(block),
            seen_count=1,
        )
        db.session.add(dev)
        db.session.commit()
        return dev.to_dict()

    @staticmethod
    def evaluate_event(
        *,
        entity_type: str,
        entity_id: int,
        metric_name: str,
        events_in_window: int,
        fingerprint_hash: str | None = None,
        payout_amount_inr: float = 0.0,
    ) -> dict:
        scope = str(entity_type or '').upper().strip()
        if not scope or entity_id <= 0:
            raise FraudTelemetryError("entity_type and positive entity_id required", 400)

        rule = VelocityThresholdRule.query.filter_by(
            entity_scope=scope, metric_name=metric_name, is_active=True
        ).first()
        max_events = rule.max_events_per_hour if rule else 10
        weight = rule.risk_weight if rule else 25.0

        dev = DeviceFingerprintLedger.query.filter_by(fingerprint_hash=fingerprint_hash).first() if fingerprint_hash else None
        prior_confirmed = FraudAnomalySignal.query.filter_by(
            entity_type=scope, entity_id=entity_id, status='CONFIRMED_FRAUD'
        ).count()

        scoring = compute_composite_risk_score(
            events_in_window=int(events_in_window),
            max_events_per_hour=max_events,
            rule_weight=weight,
            device_blocked=bool(dev and dev.is_blocked),
            prior_confirmed_flags=prior_confirmed,
        )

        signal_dict = None
        hold_dict = None
        if scoring['decision'] != 'ALLOW':
            signal = FraudAnomalySignal(
                signal_ref=f"SIG-{uuid.uuid4().hex[:10].upper()}",
                entity_type=scope,
                entity_id=entity_id,
                signal_code=f"{metric_name.upper()}_BREACH",
                severity_score=scoring['risk_score'],
                evidence_json=json.dumps({'events_in_window': events_in_window, 'device_blocked': bool(dev and dev.is_blocked)}),
                status='OPEN',
            )
            db.session.add(signal)
            db.session.flush()
            signal_dict = signal.to_dict()

            if scoring['decision'] == 'AUTO_HOLD' and float(payout_amount_inr) > 0:
                hold = FraudPayoutHold(
                    hold_ref=f"HLD-{uuid.uuid4().hex[:10].upper()}",
                    technician_id=entity_id,
                    amount_inr=round(float(payout_amount_inr), 2),
                    reason=f"Automated hold on {metric_name} anomaly (score {scoring['risk_score']})",
                    signal_id=signal.id,
                    status='HELD',
                )
                db.session.add(hold)
                db.session.flush()
                hold_dict = hold.to_dict()

        db.session.commit()
        return {'scoring': scoring, 'signal': signal_dict, 'hold': hold_dict}

    @staticmethod
    def resolve_signal(signal_id: int, new_status: str) -> dict:
        status = str(new_status or '').upper().strip()
        if status not in VALID_SIGNAL_STATUSES:
            raise FraudTelemetryError(f"Invalid signal status '{status}'", 400)
        sig = db.session.get(FraudAnomalySignal, signal_id)
        if not sig:
            raise FraudTelemetryError("Anomaly signal not found", 404)
        sig.status = status
        if status in ('FALSE_POSITIVE', 'CLEARED'):
            holds = FraudPayoutHold.query.filter_by(signal_id=sig.id, status='HELD').all()
            for h in holds:
                h.status = 'RELEASED'
        db.session.commit()
        return sig.to_dict()
