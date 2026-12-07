"""
FIXCONNECT - Technician Mentorship Service
"""

import uuid
from datetime import datetime, timezone

from backend.domains.technician_mentorship.models import (
    ApprenticeReadinessScore,
    MentorApprenticePairing,
    MentorStipendLedger,
    MentorshipShadowSession,
)
from backend.domains.technician_mentorship.validators import (
    GRADUATION_BONUS_INR,
    MentorshipError,
    SESSION_STIPEND_INR,
    evaluate_solo_readiness,
    validate_pairing_payload,
)
from backend.extensions import db


class TechnicianMentorshipService:
    @staticmethod
    def create_pairing(mentor_tech_id, apprentice_tech_id, appliance_track, target_sessions=3):
        track = validate_pairing_payload(mentor_tech_id, apprentice_tech_id, appliance_track, target_sessions)
        pairing = MentorApprenticePairing(
            pairing_ref=f'TMP-{uuid.uuid4().hex[:8].upper()}',
            mentor_tech_id=mentor_tech_id,
            apprentice_tech_id=apprentice_tech_id,
            appliance_track=track,
            target_sessions=target_sessions,
            completed_sessions=0,
            status='ACTIVE',
        )
        db.session.add(pairing)
        db.session.flush()

        readiness = ApprenticeReadinessScore(
            pairing_id=pairing.id,
            avg_mentor_score=0.0,
            sessions_count=0,
            ready_for_solo=False,
        )
        db.session.add(readiness)
        db.session.commit()
        return pairing.to_dict()

    @staticmethod
    def log_shadow_session(pairing_id, booking_ref, mentor_score, safety_passed=True, notes=''):
        pairing = db.session.get(MentorApprenticePairing, pairing_id)
        if not pairing:
            raise MentorshipError('Mentorship pairing not found', status_code=404)
        ref = (booking_ref or '').strip()
        if not ref:
            raise MentorshipError('Booking reference is required')
        if mentor_score < 1 or mentor_score > 10:
            raise MentorshipError('Mentor score must be between 1 and 10')

        session_row = MentorshipShadowSession(
            session_ref=f'TMS-{uuid.uuid4().hex[:8].upper()}',
            pairing_id=pairing.id,
            booking_ref=ref,
            mentor_score=mentor_score,
            safety_passed=bool(safety_passed),
            notes=(notes or '')[:255],
        )
        db.session.add(session_row)
        db.session.flush()

        sessions = MentorshipShadowSession.query.filter_by(pairing_id=pairing.id).all()
        pairing.completed_sessions = len(sessions)
        avg_score, ready_for_solo = evaluate_solo_readiness(sessions, pairing.target_sessions)

        readiness = ApprenticeReadinessScore.query.filter_by(pairing_id=pairing.id).first()
        if not readiness:
            readiness = ApprenticeReadinessScore(pairing_id=pairing.id)
            db.session.add(readiness)
        readiness.avg_mentor_score = avg_score
        readiness.sessions_count = len(sessions)
        readiness.ready_for_solo = ready_for_solo
        readiness.evaluated_at = datetime.now(timezone.utc)

        stipend = MentorStipendLedger(
            stipend_ref=f'TMST-{uuid.uuid4().hex[:8].upper()}',
            pairing_id=pairing.id,
            mentor_tech_id=pairing.mentor_tech_id,
            stipend_inr=SESSION_STIPEND_INR,
            milestone_label=f'Shadow co-signoff ({ref})',
            status='APPROVED',
        )
        db.session.add(stipend)

        grad_stipend = None
        if ready_for_solo and pairing.status != 'GRADUATED':
            pairing.status = 'GRADUATED'
            grad_stipend = MentorStipendLedger(
                stipend_ref=f'TMGR-{uuid.uuid4().hex[:8].upper()}',
                pairing_id=pairing.id,
                mentor_tech_id=pairing.mentor_tech_id,
                stipend_inr=GRADUATION_BONUS_INR,
                milestone_label='Apprentice solo readiness graduation',
                status='APPROVED',
            )
            db.session.add(grad_stipend)

        db.session.commit()
        return {
            'session': session_row.to_dict(),
            'pairing': pairing.to_dict(),
            'readiness': readiness.to_dict(),
            'stipend': stipend.to_dict(),
            'graduation_stipend': grad_stipend.to_dict() if grad_stipend else None,
        }

    @staticmethod
    def get_overview():
        pairings = MentorApprenticePairing.query.order_by(MentorApprenticePairing.id.desc()).all()
        sessions = MentorshipShadowSession.query.order_by(MentorshipShadowSession.id.desc()).limit(50).all()
        readiness = ApprenticeReadinessScore.query.order_by(ApprenticeReadinessScore.id.desc()).all()
        stipends = MentorStipendLedger.query.order_by(MentorStipendLedger.id.desc()).limit(50).all()
        return {
            'pairings': [p.to_dict() for p in pairings],
            'sessions': [s.to_dict() for s in sessions],
            'readiness_scores': [r.to_dict() for r in readiness],
            'stipends': [st.to_dict() for st in stipends],
        }
