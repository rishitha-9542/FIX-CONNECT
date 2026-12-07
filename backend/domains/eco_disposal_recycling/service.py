"""
FIXCONNECT - Eco Disposal & Recycling Service
"""

import uuid

from backend.domains.eco_disposal_recycling.models import (
    AuthorizedRecyclerManifest,
    EcoComplianceCertificate,
    EwastePickupRequest,
    GreenCreditReward,
)
from backend.domains.eco_disposal_recycling.validators import (
    EcoDisposalError,
    compute_green_credits,
    validate_pickup_payload,
)
from backend.extensions import db


class EcoDisposalService:
    @staticmethod
    def schedule_pickup(customer_id, appliance_category, estimated_weight_kg):
        cat = validate_pickup_payload(customer_id, appliance_category, estimated_weight_kg)
        pickup = EwastePickupRequest(
            pickup_ref=f'ECO-{uuid.uuid4().hex[:8].upper()}',
            customer_id=customer_id,
            appliance_category=cat[:32],
            estimated_weight_kg=estimated_weight_kg,
            pickup_status='SCHEDULED',
        )
        db.session.add(pickup)
        db.session.commit()
        return pickup.to_dict()

    @staticmethod
    def dispatch_manifest(pickup_id, recycler_code, actual_weight_kg, cpcb_form_code='FORM-6-EW'):
        pickup = db.session.get(EwastePickupRequest, pickup_id)
        if not pickup:
            raise EcoDisposalError('E-waste pickup request not found', status_code=404)
        recycler = (recycler_code or '').strip().upper()
        if not recycler:
            raise EcoDisposalError('Authorized recycler code is required')
        credits_inr = compute_green_credits(actual_weight_kg)

        manifest_ref = f'ECOM-{uuid.uuid4().hex[:8].upper()}'
        manifest = AuthorizedRecyclerManifest(
            manifest_ref=manifest_ref,
            pickup_id=pickup.id,
            recycler_code=recycler[:40],
            actual_weight_kg=actual_weight_kg,
            certificate_url=f'https://fixconnect.local/eco/manifests/{manifest_ref}.pdf',
        )
        db.session.add(manifest)
        db.session.flush()

        pickup.pickup_status = 'RECYCLED'
        cert = EcoComplianceCertificate(
            cert_ref=f'ECOC-{uuid.uuid4().hex[:8].upper()}',
            manifest_id=manifest.id,
            cpcb_form_code=(cpcb_form_code or 'FORM-6-EW')[:32],
            verified=True,
        )
        credit = GreenCreditReward(
            credit_ref=f'ECOG-{uuid.uuid4().hex[:8].upper()}',
            pickup_id=pickup.id,
            customer_id=pickup.customer_id,
            credits_inr=credits_inr,
            redeemed=False,
        )
        db.session.add(cert)
        db.session.add(credit)
        db.session.commit()
        return {
            'pickup': pickup.to_dict(),
            'manifest': manifest.to_dict(),
            'certificate': cert.to_dict(),
            'green_credit': credit.to_dict(),
        }

    @staticmethod
    def get_overview():
        pickups = EwastePickupRequest.query.order_by(EwastePickupRequest.id.desc()).all()
        manifests = AuthorizedRecyclerManifest.query.order_by(AuthorizedRecyclerManifest.id.desc()).limit(50).all()
        credits = GreenCreditReward.query.order_by(GreenCreditReward.id.desc()).limit(50).all()
        return {
            'pickups': [p.to_dict() for p in pickups],
            'manifests': [m.to_dict() for m in manifests],
            'green_credits': [c.to_dict() for c in credits],
        }
