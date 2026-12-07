"""
FIXCONNECT - Support Call QA Business Service
"""

import uuid

from backend.domains.support_call_qa.models import (
    AgentCoachingAction,
    QaCalibrationSession,
    SupportCallAudit,
    SupportQaRubric,
)
from backend.domains.support_call_qa.validators import SupportQaError, compute_weighted_qa_score
from backend.extensions import db


class SupportCallQaService:

    @staticmethod
    def get_overview() -> dict:
        rubrics = SupportQaRubric.query.all()
        audits = SupportCallAudit.query.order_by(SupportCallAudit.id.desc()).limit(50).all()
        actions = AgentCoachingAction.query.order_by(AgentCoachingAction.id.desc()).limit(50).all()
        avg_score = round(sum(float(a.weighted_score) for a in audits) / len(audits), 1) if audits else 0.0
        return {
            'kpis': {
                'active_rubrics': len(rubrics),
                'audits_completed': len(audits),
                'avg_qa_score': avg_score,
                'open_coaching_items': sum(1 for a in actions if not a.completed),
            },
            'rubrics': [r.to_dict() for r in rubrics],
            'audits': [a.to_dict() for a in audits],
            'coaching_actions': [c.to_dict() for c in actions],
        }

    @staticmethod
    def create_rubric(title: str, rubric_code: str = '', passing_score: float = 80.0) -> dict:
        if len(str(title or '').strip()) < 3:
            raise SupportQaError("title (>=3 chars) required", 400)
        code = str(rubric_code or '').upper().strip() or f"QA-{uuid.uuid4().hex[:5].upper()}"
        rub = SupportQaRubric(rubric_code=code, title=title.strip()[:100], passing_score=float(passing_score))
        db.session.add(rub)
        db.session.commit()
        return rub.to_dict()

    @staticmethod
    def submit_audit(rubric_id: int, agent_id: int, ticket_ref: str, empathy_score: float, policy_score: float, resolution_score: float) -> dict:
        rub = db.session.get(SupportQaRubric, rubric_id)
        if not rub:
            raise SupportQaError("QA rubric not found", 404)
        for val in (empathy_score, policy_score, resolution_score):
            if not (0.0 <= float(val) <= 100.0):
                raise SupportQaError("Sub-scores must be within [0, 100]", 422)
        weighted, passed = compute_weighted_qa_score(
            empathy_score=empathy_score,
            policy_score=policy_score,
            resolution_score=resolution_score,
            empathy_weight=rub.empathy_weight,
            policy_weight=rub.policy_accuracy_weight,
            resolution_weight=rub.resolution_weight,
            passing_score=rub.passing_score,
        )
        audit = SupportCallAudit(
            audit_ref=f"CQA-{uuid.uuid4().hex[:10].upper()}",
            rubric_id=rub.id,
            agent_id=int(agent_id),
            ticket_ref=str(ticket_ref or 'TKT-000')[:48],
            empathy_score=round(float(empathy_score), 1),
            policy_score=round(float(policy_score), 1),
            resolution_score=round(float(resolution_score), 1),
            weighted_score=weighted,
            passed=passed,
        )
        db.session.add(audit)
        db.session.flush()

        coaching_dict = None
        if not passed:
            act = AgentCoachingAction(
                action_ref=f"CCH-{uuid.uuid4().hex[:10].upper()}",
                audit_id=audit.id,
                agent_id=int(agent_id),
                focus_area=f"Remediation required (score {weighted} < {rub.passing_score})",
                completed=False,
            )
            db.session.add(act)
            db.session.flush()
            coaching_dict = act.to_dict()

        db.session.commit()
        return {'audit': audit.to_dict(), 'coaching_action': coaching_dict}

    @staticmethod
    def record_calibration(reviewer_a_score: float, reviewer_b_score: float) -> dict:
        variance = round(abs(float(reviewer_a_score) - float(reviewer_b_score)), 1)
        sess = QaCalibrationSession(
            session_ref=f"CAL-{uuid.uuid4().hex[:10].upper()}",
            reviewer_a_score=round(float(reviewer_a_score), 1),
            reviewer_b_score=round(float(reviewer_b_score), 1),
            variance_points=variance,
            calibrated=variance <= 5.0,
        )
        db.session.add(sess)
        db.session.commit()
        return sess.to_dict()
