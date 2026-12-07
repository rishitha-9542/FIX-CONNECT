"""
FIXCONNECT - Appliance Recall Notices Business Service
"""

import uuid

from backend.domains.appliance_recall_notices.models import (
    OemRecallBulletin,
    OemRecallClaim,
    RecallSafetyDispatch,
    RecalledCustomerAsset,
)
from backend.domains.appliance_recall_notices.validators import RecallNoticeError, validate_bulletin_payload
from backend.extensions import db


class ApplianceRecallService:

    @staticmethod
    def get_overview() -> dict:
        bulletins = OemRecallBulletin.query.order_by(OemRecallBulletin.id.desc()).all()
        assets = RecalledCustomerAsset.query.order_by(RecalledCustomerAsset.id.desc()).limit(50).all()
        claims = OemRecallClaim.query.order_by(OemRecallClaim.id.desc()).limit(50).all()
        return {
            'kpis': {
                'active_bulletins': sum(1 for b in bulletins if b.is_active),
                'affected_assets': len(assets),
                'remedied_units': sum(1 for a in assets if a.status == 'REMEDIED'),
                'oem_claims_inr': round(sum(float(c.claim_amount_inr) for c in claims), 2),
            },
            'bulletins': [b.to_dict() for b in bulletins],
            'assets': [a.to_dict() for a in assets],
        }

    @staticmethod
    def publish_bulletin(payload: dict) -> dict:
        data = validate_bulletin_payload(payload)
        code = data['bulletin_code'] or f"REC-{data['manufacturer'][:3].upper()}-{uuid.uuid4().hex[:5].upper()}"
        if OemRecallBulletin.query.filter_by(bulletin_code=code).first():
            raise RecallNoticeError(f"Bulletin '{code}' already exists", 409)
        data['bulletin_code'] = code
        bul = OemRecallBulletin(**data)
        db.session.add(bul)
        db.session.commit()
        return bul.to_dict()

    @staticmethod
    def match_customer_serial(customer_id: int, serial_number: str) -> dict:
        sn = str(serial_number or '').upper().strip()
        if customer_id <= 0 or len(sn) < 4:
            raise RecallNoticeError("Positive customer_id and serial_number required", 400)
        bulletins = OemRecallBulletin.query.filter_by(is_active=True).all()
        matched = next((b for b in bulletins if sn.startswith(b.serial_prefix)), None)
        if not matched:
            return {'recalled': False, 'asset': None}
        asset = RecalledCustomerAsset(
            match_ref=f"RAS-{uuid.uuid4().hex[:10].upper()}",
            bulletin_id=matched.id,
            customer_id=customer_id,
            serial_number=sn[:64],
            status='NOTIFIED',
        )
        db.session.add(asset)
        db.session.commit()
        return {'recalled': True, 'bulletin': matched.to_dict(), 'asset': asset.to_dict()}

    @staticmethod
    def book_zero_fee_remedy(asset_id: int, remedy_notes: str = 'Safety relay retrofit completed') -> dict:
        asset = db.session.get(RecalledCustomerAsset, asset_id)
        if not asset:
            raise RecallNoticeError("Recalled asset not found", 404)
        dispatch = RecallSafetyDispatch(
            dispatch_ref=f"RSD-{uuid.uuid4().hex[:10].upper()}",
            asset_id=asset.id,
            booking_fee_inr=0.0,
            inspection_fee_inr=0.0,
            remedy_notes=str(remedy_notes)[:180],
        )
        asset.status = 'REMEDIED'
        db.session.add(dispatch)
        db.session.commit()
        return {'dispatch': dispatch.to_dict(), 'asset': asset.to_dict()}

    @staticmethod
    def submit_oem_claim(bulletin_id: int, claim_per_unit_inr: float = 850.0) -> dict:
        bul = db.session.get(OemRecallBulletin, bulletin_id)
        if not bul:
            raise RecallNoticeError("Recall bulletin not found", 404)
        remedied = RecalledCustomerAsset.query.filter_by(bulletin_id=bul.id, status='REMEDIED').count()
        if remedied <= 0:
            raise RecallNoticeError("No remedied units to claim", 422)
        claim = OemRecallClaim(
            claim_ref=f"ORC-{uuid.uuid4().hex[:10].upper()}",
            bulletin_id=bul.id,
            units_remedied=remedied,
            claim_amount_inr=round(float(remedied) * float(claim_per_unit_inr), 2),
            settled=False,
        )
        db.session.add(claim)
        db.session.commit()
        return claim.to_dict()
