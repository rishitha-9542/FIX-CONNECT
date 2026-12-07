"""
FIXCONNECT - Support Call QA ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class SupportQaRubric(db.Model):
    __tablename__ = 'cqa_qa_rubrics'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    rubric_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    title = db.Column(db.String(100), nullable=False)
    empathy_weight = db.Column(db.Float, nullable=False, default=0.3)
    policy_accuracy_weight = db.Column(db.Float, nullable=False, default=0.4)
    resolution_weight = db.Column(db.Float, nullable=False, default=0.3)
    passing_score = db.Column(db.Float, nullable=False, default=80.0)

    def to_dict(self):
        return {
            'id': self.id,
            'rubric_code': self.rubric_code,
            'title': self.title,
            'empathy_weight': round(float(self.empathy_weight), 2),
            'policy_accuracy_weight': round(float(self.policy_accuracy_weight), 2),
            'resolution_weight': round(float(self.resolution_weight), 2),
            'passing_score': round(float(self.passing_score), 1),
        }


class SupportCallAudit(db.Model):
    __tablename__ = 'cqa_call_audits'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    audit_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    rubric_id = db.Column(
        db.Integer,
        db.ForeignKey('cqa_qa_rubrics.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )
    agent_id = db.Column(db.Integer, nullable=False, index=True)
    ticket_ref = db.Column(db.String(48), nullable=False)
    empathy_score = db.Column(db.Float, nullable=False)
    policy_score = db.Column(db.Float, nullable=False)
    resolution_score = db.Column(db.Float, nullable=False)
    weighted_score = db.Column(db.Float, nullable=False)
    passed = db.Column(db.Boolean, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'audit_ref': self.audit_ref,
            'rubric_id': self.rubric_id,
            'agent_id': self.agent_id,
            'ticket_ref': self.ticket_ref,
            'empathy_score': round(float(self.empathy_score), 1),
            'policy_score': round(float(self.policy_score), 1),
            'resolution_score': round(float(self.resolution_score), 1),
            'weighted_score': round(float(self.weighted_score), 1),
            'passed': bool(self.passed),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class AgentCoachingAction(db.Model):
    __tablename__ = 'cqa_coaching_actions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    action_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    audit_id = db.Column(
        db.Integer,
        db.ForeignKey('cqa_call_audits.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    agent_id = db.Column(db.Integer, nullable=False, index=True)
    focus_area = db.Column(db.String(140), nullable=False)
    completed = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'action_ref': self.action_ref,
            'audit_id': self.audit_id,
            'agent_id': self.agent_id,
            'focus_area': self.focus_area,
            'completed': bool(self.completed),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class QaCalibrationSession(db.Model):
    __tablename__ = 'cqa_calibration_sessions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    session_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    reviewer_a_score = db.Column(db.Float, nullable=False)
    reviewer_b_score = db.Column(db.Float, nullable=False)
    variance_points = db.Column(db.Float, nullable=False)
    calibrated = db.Column(db.Boolean, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'session_ref': self.session_ref,
            'reviewer_a_score': round(float(self.reviewer_a_score), 1),
            'reviewer_b_score': round(float(self.reviewer_b_score), 1),
            'variance_points': round(float(self.variance_points), 1),
            'calibrated': bool(self.calibrated),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
