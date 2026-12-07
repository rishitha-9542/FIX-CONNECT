"""
FIXCONNECT - Digital Warranty Cards Service
"""

import uuid

from backend.domains.digital_warranty_cards.models import (
    DigitalWarrantyPasscard,
    WarrantyCoveragePerk,
    WarrantyPreClaimCheck,
    WarrantyTransferRecord,
)
from backend.domains.digital_warranty_cards.validators import (
    DigitalWarrantyError,
    INSPECTION_CAP_INR,
    validate_issue_payload,
)
from backend.extensions import db


class DigitalWarrantyService:
    @staticmethod
    def issue_passcard(serial_number, appliance_type, owner_user_id, coverage_months=12):
        sn, appliance = validate_issue_payload(serial_number, appliance_type, owner_user_id, coverage_months)
        card = DigitalWarrantyPasscard(
            card_ref=f'DWC-{uuid.uuid4().hex[:8].upper()}',
            serial_number=sn,
            appliance_type=appliance,
            owner_user_id=owner_user_id,
            coverage_months=coverage_months,
            qr_token=f'QR-{uuid.uuid4().hex[:12].upper()}',
            status='ACTIVE',
        )
        db.session.add(card)
        db.session.flush()

        perk = WarrantyCoveragePerk(
            card_id=card.id,
            perk_code='ZERO_FEE_PRIORITY_CALLOUT',
            remaining_claims=2,
            inspection_cap_inr=INSPECTION_CAP_INR,
        )
        db.session.add(perk)
        db.session.commit()
        return {'card': card.to_dict(), 'perk': perk.to_dict()}

    @staticmethod
    def transfer_ownership(card_id, to_user_id, actor_user_id, is_admin=False):
        card = db.session.get(DigitalWarrantyPasscard, card_id)
        if not card:
            raise DigitalWarrantyError('Warranty card not found', status_code=404)
        if not is_admin and card.owner_user_id != actor_user_id:
            raise DigitalWarrantyError('Only current card owner or admin may transfer warranty', status_code=403)
        if not to_user_id or to_user_id == card.owner_user_id:
            raise DigitalWarrantyError('Target owner_user_id must differ from current owner')

        prev_owner = card.owner_user_id
        card.owner_user_id = to_user_id
        transfer = WarrantyTransferRecord(
            transfer_ref=f'DWT-{uuid.uuid4().hex[:8].upper()}',
            card_id=card.id,
            from_user_id=prev_owner,
            to_user_id=to_user_id,
        )
        db.session.add(transfer)
        db.session.commit()
        return {'card': card.to_dict(), 'transfer': transfer.to_dict()}

    @staticmethod
    def verify_pre_claim(card_id, booking_ref):
        card = db.session.get(DigitalWarrantyPasscard, card_id)
        if not card:
            raise DigitalWarrantyError('Warranty card not found', status_code=404)
        ref = (booking_ref or '').strip()
        if not ref:
            raise DigitalWarrantyError('Booking reference is required')

        perk = WarrantyCoveragePerk.query.filter_by(card_id=card.id).first()
        has_claims = perk is not None and perk.remaining_claims > 0
        eligible = card.status == 'ACTIVE' and has_claims
        reason = 'Eligible under active passcard' if eligible else 'No remaining claims or inactive card'
        if eligible and perk:
            perk.remaining_claims -= 1

        check = WarrantyPreClaimCheck(
            check_ref=f'DWV-{uuid.uuid4().hex[:8].upper()}',
            card_id=card.id,
            booking_ref=ref,
            is_eligible=eligible,
            reason=reason,
        )
        db.session.add(check)
        db.session.commit()
        return {'check': check.to_dict(), 'remaining_claims': perk.remaining_claims if perk else 0}

    @staticmethod
    def get_overview():
        cards = DigitalWarrantyPasscard.query.order_by(DigitalWarrantyPasscard.id.desc()).all()
        transfers = WarrantyTransferRecord.query.order_by(WarrantyTransferRecord.id.desc()).limit(50).all()
        checks = WarrantyPreClaimCheck.query.order_by(WarrantyPreClaimCheck.id.desc()).limit(50).all()
        return {
            'cards': [c.to_dict() for c in cards],
            'transfers': [t.to_dict() for t in transfers],
            'preclaim_checks': [ch.to_dict() for ch in checks],
        }
