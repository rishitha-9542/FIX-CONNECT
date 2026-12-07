"""
FIXCONNECT - Alert Routing Business Service
"""

import uuid

from backend.domains.alert_routing.models import (
    AlertRoutingPolicy,
    IncidentPageDelivery,
    OnCallShiftRoster,
    OperationalIncident,
)
from backend.domains.alert_routing.validators import AlertRoutingError, validate_policy_payload
from backend.extensions import db


class AlertRoutingService:

    @staticmethod
    def get_overview() -> dict:
        policies = AlertRoutingPolicy.query.order_by(AlertRoutingPolicy.id.desc()).all()
        shifts = OnCallShiftRoster.query.filter_by(is_active=True).all()
        incidents = OperationalIncident.query.order_by(OperationalIncident.id.desc()).limit(50).all()
        return {
            'kpis': {
                'active_policies': sum(1 for p in policies if p.is_active),
                'active_oncall_shifts': len(shifts),
                'open_incidents': sum(1 for i in incidents if i.status != 'RESOLVED'),
                'sev1_incidents': sum(1 for i in incidents if i.severity == 'SEV1' and i.status != 'RESOLVED'),
            },
            'policies': [p.to_dict() for p in policies],
            'shifts': [s.to_dict() for s in shifts],
            'incidents': [i.to_dict() for i in incidents],
        }

    @staticmethod
    def create_policy(payload: dict) -> dict:
        data = validate_policy_payload(payload)
        code = data['policy_code'] or f"ALR-{data['service_domain'][:4]}-{uuid.uuid4().hex[:4].upper()}"
        if AlertRoutingPolicy.query.filter_by(policy_code=code).first():
            raise AlertRoutingError(f"Policy '{code}' already exists", 409)
        pol = AlertRoutingPolicy(
            policy_code=code,
            service_domain=data['service_domain'],
            severity=data['severity'],
            primary_channel=data['primary_channel'],
            ack_timeout_mins=data['ack_timeout_mins'],
            is_active=True,
        )
        db.session.add(pol)
        db.session.commit()
        return pol.to_dict()

    @staticmethod
    def add_oncall_shift(service_domain: str, engineer_name: str, engineer_contact: str, shift_date: str) -> dict:
        if not service_domain or not engineer_name or not engineer_contact:
            raise AlertRoutingError("service_domain, engineer_name, and engineer_contact required", 400)
        shift = OnCallShiftRoster(
            shift_ref=f"SHF-{uuid.uuid4().hex[:8].upper()}",
            service_domain=str(service_domain).upper().strip()[:48],
            engineer_name=str(engineer_name).strip()[:80],
            engineer_contact=str(engineer_contact).strip()[:80],
            shift_date=str(shift_date or '2026-12-07')[:10],
            is_active=True,
        )
        db.session.add(shift)
        db.session.commit()
        return shift.to_dict()

    @staticmethod
    def trigger_incident(policy_id: int, summary: str) -> dict:
        pol = db.session.get(AlertRoutingPolicy, policy_id)
        if not pol or not pol.is_active:
            raise AlertRoutingError("Active alert policy not found", 404)
        if len(str(summary or '').strip()) < 4:
            raise AlertRoutingError("summary must be at least 4 characters", 400)

        shift = OnCallShiftRoster.query.filter_by(service_domain=pol.service_domain, is_active=True).order_by(OnCallShiftRoster.id.desc()).first()
        assignee = shift.engineer_name if shift else 'OPS-FALLBACK-DESK'
        target = shift.engineer_contact if shift else '#fixconnect-ops-alerts'

        inc = OperationalIncident(
            incident_ref=f"INC-{uuid.uuid4().hex[:10].upper()}",
            policy_id=pol.id,
            summary=str(summary).strip()[:200],
            severity=pol.severity,
            assigned_engineer=assignee,
            status='TRIGGERED',
        )
        db.session.add(inc)
        db.session.flush()

        page = IncidentPageDelivery(
            page_ref=f"PAG-{uuid.uuid4().hex[:10].upper()}",
            incident_id=inc.id,
            channel=pol.primary_channel,
            target=target,
            status='SENT',
        )
        db.session.add(page)
        db.session.commit()
        return {'incident': inc.to_dict(), 'page': page.to_dict()}

    @staticmethod
    def transition_incident(incident_id: int, new_status: str) -> dict:
        st = str(new_status or '').upper().strip()
        if st not in {'ACKNOWLEDGED', 'RESOLVED'}:
            raise AlertRoutingError("Status must be ACKNOWLEDGED or RESOLVED", 400)
        inc = db.session.get(OperationalIncident, incident_id)
        if not inc:
            raise AlertRoutingError("Incident not found", 404)
        inc.status = st
        if st == 'ACKNOWLEDGED':
            pages = IncidentPageDelivery.query.filter_by(incident_id=inc.id, status='SENT').all()
            for p in pages:
                p.status = 'ACKED'
        db.session.commit()
        return inc.to_dict()
