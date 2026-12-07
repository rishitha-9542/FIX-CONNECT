"""
FIXCONNECT - Partner Onboarding Business Service
"""

import uuid

from backend.domains.partner_onboarding.models import (
    PartnerApplication,
    PartnerBackgroundCheck,
    PartnerKycDocument,
    StarterKitAssignment,
)
from backend.domains.partner_onboarding.onboarding_engine import compute_readiness_score
from backend.domains.partner_onboarding.validators import (
    VALID_SIZES,
    OnboardingError,
    validate_application,
    validate_kyc_doc,
)
from backend.extensions import db


class PartnerOnboardingService:

    @staticmethod
    def _recompute_application(app_obj: PartnerApplication) -> None:
        docs = PartnerKycDocument.query.filter_by(application_id=app_obj.id, verification_status='VERIFIED').all()
        verified_types = {d.doc_type for d in docs}
        bgv = PartnerBackgroundCheck.query.filter_by(application_id=app_obj.id).order_by(PartnerBackgroundCheck.id.desc()).first()
        kit = StarterKitAssignment.query.filter_by(application_id=app_obj.id).order_by(StarterKitAssignment.id.desc()).first()

        bgv_clear = bool(bgv and bgv.result == 'CLEAR')
        kit_dispatched = bool(kit and kit.dispatched)

        app_obj.readiness_score = compute_readiness_score(
            verified_doc_types=verified_types,
            bgv_clear=bgv_clear,
            experience_years=app_obj.experience_years,
            kit_dispatched=kit_dispatched,
        )

        if app_obj.stage != 'REJECTED':
            if {'AADHAAR', 'PAN'}.issubset(verified_types) and bgv_clear and kit_dispatched:
                app_obj.stage = 'ACTIVE_PARTNER'
            elif {'AADHAAR', 'PAN'}.issubset(verified_types) and bgv_clear:
                app_obj.stage = 'BGV_PASSED'
            elif {'AADHAAR', 'PAN'}.issubset(verified_types):
                app_obj.stage = 'DOCS_VERIFIED'

    @staticmethod
    def get_overview() -> dict:
        apps = PartnerApplication.query.order_by(PartnerApplication.id.desc()).limit(50).all()
        docs = PartnerKycDocument.query.order_by(PartnerKycDocument.id.desc()).limit(50).all()
        bgvs = PartnerBackgroundCheck.query.order_by(PartnerBackgroundCheck.id.desc()).limit(50).all()
        kits = StarterKitAssignment.query.order_by(StarterKitAssignment.id.desc()).limit(50).all()

        return {
            'kpis': {
                'total_applications': len(apps),
                'active_partners': sum(1 for a in apps if a.stage == 'ACTIVE_PARTNER'),
                'pending_kyc_docs': sum(1 for d in docs if d.verification_status == 'PENDING'),
                'bgv_cleared': sum(1 for b in bgvs if b.result == 'CLEAR'),
                'kits_dispatched': sum(1 for k in kits if k.dispatched),
            },
            'applications': [a.to_dict() for a in apps],
            'documents': [d.to_dict() for d in docs],
            'bgv_checks': [b.to_dict() for b in bgvs],
            'kit_assignments': [k.to_dict() for k in kits],
        }

    @staticmethod
    def submit_application(payload: dict) -> dict:
        data = validate_application(payload)
        app_obj = PartnerApplication(
            application_ref=f"POB-{uuid.uuid4().hex[:10].upper()}",
            applicant_name=data['applicant_name'],
            phone=data['phone'],
            city_code=data['city_code'],
            primary_trade=data['primary_trade'],
            experience_years=data['experience_years'],
            stage='APPLIED',
            readiness_score=min(10.0, float(data['experience_years']) * 2.0),
        )
        db.session.add(app_obj)
        db.session.commit()
        return app_obj.to_dict()

    @staticmethod
    def submit_and_verify_doc(application_id: int, payload: dict, admin_id: int, status: str = 'VERIFIED') -> dict:
        app_obj = db.session.get(PartnerApplication, application_id)
        if not app_obj:
            raise OnboardingError("Partner application not found", 404)
        data = validate_kyc_doc(payload)
        doc = PartnerKycDocument(
            doc_ref=f"KYC-{uuid.uuid4().hex[:10].upper()}",
            application_id=app_obj.id,
            doc_type=data['doc_type'],
            masked_number=data['masked_number'],
            verification_status=str(status).upper(),
            reviewer_id=admin_id,
        )
        db.session.add(doc)
        db.session.flush()
        PartnerOnboardingService._recompute_application(app_obj)
        db.session.commit()
        return {'document': doc.to_dict(), 'application': app_obj.to_dict()}

    @staticmethod
    def record_bgv(application_id: int, agency_name: str, police_ok: bool, address_ok: bool) -> dict:
        app_obj = db.session.get(PartnerApplication, application_id)
        if not app_obj:
            raise OnboardingError("Partner application not found", 404)
        result = 'CLEAR' if (police_ok and address_ok) else 'ADVERSE'
        bgv = PartnerBackgroundCheck(
            bgv_ref=f"BGV-{uuid.uuid4().hex[:10].upper()}",
            application_id=app_obj.id,
            agency_name=str(agency_name or 'AuthBridge India')[:80],
            police_clearance_ok=bool(police_ok),
            address_verified_ok=bool(address_ok),
            result=result,
        )
        db.session.add(bgv)
        if result == 'ADVERSE':
            app_obj.stage = 'REJECTED'
        db.session.flush()
        PartnerOnboardingService._recompute_application(app_obj)
        db.session.commit()
        return {'bgv': bgv.to_dict(), 'application': app_obj.to_dict()}

    @staticmethod
    def assign_kit(application_id: int, kit_sku: str, uniform_size: str = 'L', deposit_inr: float = 1500.0) -> dict:
        app_obj = db.session.get(PartnerApplication, application_id)
        if not app_obj:
            raise OnboardingError("Partner application not found", 404)
        if app_obj.stage not in ('BGV_PASSED', 'ACTIVE_PARTNER'):
            raise OnboardingError("Starter kit requires BGV clearance before dispatch", 422)
        size = str(uniform_size or 'L').upper().strip()
        if size not in VALID_SIZES:
            raise OnboardingError(f"Invalid uniform_size '{size}'", 400)
        kit = StarterKitAssignment(
            kit_ref=f"KIT-{uuid.uuid4().hex[:10].upper()}",
            application_id=app_obj.id,
            kit_sku=str(kit_sku or 'FC-STARTER-KIT-V2')[:40],
            uniform_size=size,
            security_deposit_inr=round(float(deposit_inr), 2),
            dispatched=True,
        )
        db.session.add(kit)
        db.session.flush()
        PartnerOnboardingService._recompute_application(app_obj)
        db.session.commit()
        return {'kit': kit.to_dict(), 'application': app_obj.to_dict()}
