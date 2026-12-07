"""
FIXCONNECT - Technician Mentorship ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class MentorApprenticePairing(db.Model):
    __tablename__ = 'tm_pairings'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    pairing_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    mentor_tech_id = db.Column(db.Integer, nullable=False, index=True)
    apprentice_tech_id = db.Column(db.Integer, nullable=False, index=True)
    appliance_track = db.Column(db.String(32), nullable=False, default='AC')
    target_sessions = db.Column(db.Integer, nullable=False, default=5)
    completed_sessions = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(24), nullable=False, default='ACTIVE', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'pairing_ref': self.pairing_ref,
            'mentor_tech_id': self.mentor_tech_id,
            'apprentice_tech_id': self.apprentice_tech_id,
            'appliance_track': self.appliance_track,
            'target_sessions': self.target_sessions,
            'completed_sessions': self.completed_sessions,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class MentorshipShadowSession(db.Model):
    __tablename__ = 'tm_shadow_sessions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    session_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    pairing_id = db.Column(
        db.Integer,
        db.ForeignKey('tm_pairings.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    booking_ref = db.Column(db.String(48), nullable=False)
    mentor_score = db.Column(db.Integer, nullable=False)
    safety_passed = db.Column(db.Boolean, nullable=False, default=True)
    notes = db.Column(db.String(255), nullable=True)
    recorded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'session_ref': self.session_ref,
            'pairing_id': self.pairing_id,
            'booking_ref': self.booking_ref,
            'mentor_score': self.mentor_score,
            'safety_passed': bool(self.safety_passed),
            'notes': self.notes,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
        }


class ApprenticeReadinessScore(db.Model):
    __tablename__ = 'tm_readiness_scores'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    pairing_id = db.Column(
        db.Integer,
        db.ForeignKey('tm_pairings.id', ondelete='CASCADE'),
        nullable=False,
        unique=True,
        index=True,
    )
    avg_mentor_score = db.Column(db.Float, nullable=False, default=0.0)
    sessions_count = db.Column(db.Integer, nullable=False, default=0)
    ready_for_solo = db.Column(db.Boolean, nullable=False, default=False)
    evaluated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'pairing_id': self.pairing_id,
            'avg_mentor_score': round(float(self.avg_mentor_score), 2),
            'sessions_count': self.sessions_count,
            'ready_for_solo': bool(self.ready_for_solo),
            'evaluated_at': self.evaluated_at.isoformat() if self.evaluated_at else None,
        }


class MentorStipendLedger(db.Model):
    __tablename__ = 'tm_mentor_stipends'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    stipend_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    pairing_id = db.Column(
        db.Integer,
        db.ForeignKey('tm_pairings.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    mentor_tech_id = db.Column(db.Integer, nullable=False, index=True)
    stipend_inr = db.Column(db.Float, nullable=False)
    milestone_label = db.Column(db.String(80), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='APPROVED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'stipend_ref': self.stipend_ref,
            'pairing_id': self.pairing_id,
            'mentor_tech_id': self.mentor_tech_id,
            'stipend_inr': round(float(self.stipend_inr), 2),
            'milestone_label': self.milestone_label,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
