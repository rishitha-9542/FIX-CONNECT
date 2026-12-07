"""
FIXCONNECT - Diagnostic Knowledge Business Service
"""

import uuid

from backend.domains.diagnostic_knowledge.affinity_engine import compute_posterior_affinity
from backend.domains.diagnostic_knowledge.models import (
    ApplianceSymptom,
    DiagnosticOutcomeLog,
    DiagnosticRepairTip,
    FaultDiagnosisNode,
)
from backend.domains.diagnostic_knowledge.validators import (
    DiagnosticKnowledgeError,
    validate_hypothesis_payload,
)
from backend.extensions import db


class DiagnosticKnowledgeService:

    @staticmethod
    def get_overview() -> dict:
        symptoms = ApplianceSymptom.query.order_by(ApplianceSymptom.id.desc()).limit(50).all()
        nodes = FaultDiagnosisNode.query.order_by(FaultDiagnosisNode.confidence_prior.desc()).limit(50).all()
        outcomes = DiagnosticOutcomeLog.query.order_by(DiagnosticOutcomeLog.id.desc()).limit(50).all()
        ftf_rate = round(
            (sum(1 for o in outcomes if o.first_time_fix) * 100.0) / len(outcomes),
            1,
        ) if outcomes else 100.0
        return {
            'kpis': {
                'symptoms_indexed': len(symptoms),
                'fault_hypotheses': len(nodes),
                'outcomes_logged': len(outcomes),
                'first_time_fix_rate_pct': ftf_rate,
            },
            'symptoms': [s.to_dict() for s in symptoms],
            'hypotheses': [n.to_dict() for n in nodes],
            'outcomes': [o.to_dict() for o in outcomes],
        }

    @staticmethod
    def create_symptom(device_category: str, symptom_title: str, symptom_code: str = '', severity_hint: str = 'MEDIUM') -> dict:
        cat = str(device_category or '').upper().strip()
        title = str(symptom_title or '').strip()
        if not cat or len(title) < 4:
            raise DiagnosticKnowledgeError("device_category and symptom_title required", 400)
        code = str(symptom_code or '').upper().strip() or f"SYM-{cat[:3]}-{uuid.uuid4().hex[:5].upper()}"
        if ApplianceSymptom.query.filter_by(symptom_code=code).first():
            raise DiagnosticKnowledgeError(f"Symptom code '{code}' already exists", 409)
        sym = ApplianceSymptom(
            symptom_code=code,
            device_category=cat[:48],
            symptom_title=title[:120],
            severity_hint=str(severity_hint or 'MEDIUM').upper()[:16],
        )
        db.session.add(sym)
        db.session.commit()
        return sym.to_dict()

    @staticmethod
    def add_hypothesis(payload: dict) -> dict:
        data = validate_hypothesis_payload(payload)
        if not db.session.get(ApplianceSymptom, data['symptom_id']):
            raise DiagnosticKnowledgeError("Referenced symptom not found", 404)
        code = data['fault_code'] or f"FLT-{uuid.uuid4().hex[:6].upper()}"
        node = FaultDiagnosisNode(
            fault_code=code,
            symptom_id=data['symptom_id'],
            root_cause=data['root_cause'],
            recommended_part_sku=data['recommended_part_sku'],
            estimated_labor_mins=data['estimated_labor_mins'],
            confidence_prior=data['confidence_prior'],
        )
        db.session.add(node)
        db.session.commit()
        return node.to_dict()

    @staticmethod
    def recommend_parts(symptom_code: str) -> dict:
        sym = ApplianceSymptom.query.filter_by(symptom_code=str(symptom_code or '').upper().strip()).first()
        if not sym:
            raise DiagnosticKnowledgeError("Symptom code not found", 404)
        nodes = FaultDiagnosisNode.query.filter_by(symptom_id=sym.id).all()
        ranked = []
        for n in nodes:
            logs = DiagnosticOutcomeLog.query.filter_by(fault_node_id=n.id).all()
            matched = sum(1 for l in logs if l.actual_part_used == n.recommended_part_sku and l.first_time_fix)
            score = compute_posterior_affinity(n.confidence_prior, matched, len(logs))
            item = n.to_dict()
            item['posterior_confidence'] = score
            ranked.append(item)
        ranked.sort(key=lambda r: r['posterior_confidence'], reverse=True)
        return {'symptom': sym.to_dict(), 'recommendations': ranked}

    @staticmethod
    def log_outcome(booking_id: int, fault_node_id: int, actual_part_used: str, first_time_fix: bool = True) -> dict:
        if booking_id <= 0 or not str(actual_part_used or '').strip():
            raise DiagnosticKnowledgeError("booking_id and actual_part_used required", 400)
        if not db.session.get(FaultDiagnosisNode, fault_node_id):
            raise DiagnosticKnowledgeError("Fault hypothesis node not found", 404)
        log = DiagnosticOutcomeLog(
            outcome_ref=f"OUT-{uuid.uuid4().hex[:10].upper()}",
            booking_id=booking_id,
            fault_node_id=fault_node_id,
            actual_part_used=str(actual_part_used).upper().strip()[:40],
            first_time_fix=bool(first_time_fix),
        )
        db.session.add(log)
        db.session.commit()
        return log.to_dict()
