"""
FIXCONNECT - Skill Certification Service Layer
"""

from datetime import date, timedelta
import uuid

from backend.extensions import db
from backend.domains.skill_certification.models import (
    CertificationTrack,
    TechnicianSkillLicense,
    MentorRideAlongAssessment,
    DispatchEligibilityCheckLog,
)
from backend.domains.skill_certification.validators import (
    CertNotFoundError,
    CertValidationError,
    validate_assessment_scores,
    validate_track_payload,
)
from backend.domains.skill_certification.certification_engine import (
    compute_composite_assessment,
    evaluate_license_status,
)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10].upper()}"


class SkillCertificationService:

    @staticmethod
    def create_track(payload: dict) -> dict:
        clean = validate_track_payload(payload)
        track = CertificationTrack(
            track_code=_gen_ref('TRK'),
            device_category=clean['device_category'],
            safety_tier=clean['safety_tier'],
            validity_months=clean['validity_months'],
            min_practical_score=clean['min_practical_score'],
            requires_mentor_signoff=clean['requires_mentor_signoff'],
        )
        db.session.add(track)
        db.session.commit()
        return track.to_dict()

    @staticmethod
    def record_mentor_assessment(payload: dict) -> dict:
        tech_id = int(payload.get('technician_id', 0))
        mentor_id = int(payload.get('mentor_technician_id', 0))
        track_id = int(payload.get('track_id', 0))
        if tech_id < 1 or mentor_id < 1 or tech_id == mentor_id:
            raise CertValidationError("Distinct technician_id and mentor_technician_id are required")

        track = db.session.get(CertificationTrack, track_id)
        if not track:
            raise CertNotFoundError(f"Certification track #{track_id} not found")

        s, d, c = validate_assessment_scores(
            int(payload.get('safety_score', 0)),
            int(payload.get('diagnostics_score', 0)),
            int(payload.get('customer_comms_score', 0)),
        )
        composite, passed = compute_composite_assessment(s, d, c, track.min_practical_score)

        assm = MentorRideAlongAssessment(
            assessment_ref=_gen_ref('MNT'),
            technician_id=tech_id,
            mentor_technician_id=mentor_id,
            track_id=track.id,
            safety_score=s,
            diagnostics_score=d,
            customer_comms_score=c,
            composite_score=composite,
            passed=passed,
            notes=str(payload.get('notes') or '').strip() or None,
        )
        db.session.add(assm)
        db.session.commit()
        return assm.to_dict()

    @staticmethod
    def issue_license(technician_id: int, track_id: int, practical_score: int) -> dict:
        track = db.session.get(CertificationTrack, int(track_id))
        if not track:
            raise CertNotFoundError(f"Certification track #{track_id} not found")
        if practical_score < track.min_practical_score:
            raise CertValidationError(f"Score {practical_score} below track minimum {track.min_practical_score}")

        if track.requires_mentor_signoff:
            passed_mentor = MentorRideAlongAssessment.query.filter_by(
                technician_id=technician_id,
                track_id=track.id,
                passed=True,
            ).first()
            if not passed_mentor:
                raise CertValidationError("Passing mentor ride-along signoff is required before license issuance")

        today = date.today()
        expires = today + timedelta(days=30 * track.validity_months)
        lic = TechnicianSkillLicense(
            license_number=_gen_ref('LIC'),
            technician_id=technician_id,
            track_id=track.id,
            practical_score=practical_score,
            issued_date=today.isoformat(),
            expires_date=expires.isoformat(),
            status='ACTIVE',
        )
        db.session.add(lic)
        db.session.commit()
        return lic.to_dict()

    @staticmethod
    def revoke_license(license_id: int) -> dict:
        lic = db.session.get(TechnicianSkillLicense, int(license_id))
        if not lic:
            raise CertNotFoundError(f"License #{license_id} not found")
        lic.status = 'REVOKED'
        db.session.commit()
        return lic.to_dict()

    @staticmethod
    def evaluate_dispatch_eligibility(technician_id: int, device_category: str) -> dict:
        cat = str(device_category or '').strip().upper().replace(' ', '_')
        tracks = CertificationTrack.query.filter_by(device_category=cat).all()
        if not tracks:
            reason = f"No mandatory safety license track configured for {cat}"
            eligible = True
        else:
            track_ids = [t.id for t in tracks]
            licenses = TechnicianSkillLicense.query.filter(
                TechnicianSkillLicense.technician_id == technician_id,
                TechnicianSkillLicense.track_id.in_(track_ids),
            ).all()
            valid = [
                lic for lic in licenses
                if evaluate_license_status(lic.expires_date, lic.status) in {'ACTIVE', 'EXPIRING_SOON'}
            ]
            eligible = len(valid) > 0
            reason = (
                f"Verified active license {valid[0].license_number}"
                if eligible
                else f"Technician #{technician_id} lacks active certification for {cat}"
            )

        log = DispatchEligibilityCheckLog(
            check_ref=_gen_ref('ELG'),
            technician_id=technician_id,
            device_category=cat[:64],
            eligible=eligible,
            reason=reason[:200],
        )
        db.session.add(log)
        db.session.commit()
        return log.to_dict()

    @staticmethod
    def get_overview() -> dict:
        tracks = CertificationTrack.query.order_by(CertificationTrack.id.desc()).all()
        licenses = TechnicianSkillLicense.query.order_by(TechnicianSkillLicense.id.desc()).all()
        return {
            'total_tracks': len(tracks),
            'active_licenses': sum(1 for l in licenses if l.status in {'ACTIVE', 'EXPIRING_SOON'}),
            'revoked_licenses': sum(1 for l in licenses if l.status == 'REVOKED'),
            'tracks': [t.to_dict() for t in tracks[:15]],
            'licenses': [l.to_dict() for l in licenses[:15]],
        }
