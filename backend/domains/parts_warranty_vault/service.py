"""
FIXCONNECT - Parts Warranty Vault Service Layer
"""

import uuid

from backend.extensions import db
from backend.domains.parts_warranty_vault.models import (
    OemPartAuthenticitySeal,
    ManufacturerRecallCampaign,
    RefrigerantCylTracking,
    PartRecallClaim,
)
from backend.domains.parts_warranty_vault.validators import (
    ALLOWED_RECALL_SEVERITIES,
    PartsVaultNotFoundError,
    PartsVaultValidationError,
    validate_refrigerant_payload,
    validate_seal_payload,
)
from backend.domains.parts_warranty_vault.authenticity_engine import (
    compute_seal_signature,
    evaluate_refrigerant_mass_balance,
    verify_seal_signature,
)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10].upper()}"


class PartsVaultService:

    @staticmethod
    def register_oem_seal(payload: dict) -> dict:
        clean = validate_seal_payload(payload)
        sig = compute_seal_signature(clean['part_sku'], clean['batch_code'], clean['serial_number'])
        seal = OemPartAuthenticitySeal(
            seal_code=_gen_ref('OEM'),
            part_sku=clean['part_sku'],
            manufacturer=clean['manufacturer'],
            batch_code=clean['batch_code'],
            serial_number=clean['serial_number'],
            hmac_signature=sig,
            oem_warranty_months=clean['oem_warranty_months'],
            status='AUTHENTIC',
        )
        db.session.add(seal)
        db.session.commit()
        return seal.to_dict()

    @staticmethod
    def verify_part_seal(serial_number: str, provided_signature: str | None = None) -> dict:
        serial = str(serial_number or '').strip().upper()
        seal = OemPartAuthenticitySeal.query.filter_by(serial_number=serial).first()
        if not seal:
            return {'verified': False, 'status': 'UNKNOWN_COUNTERFEIT', 'serial_number': serial}

        seal.verification_count = (seal.verification_count or 0) + 1
        sig_ok = True
        if provided_signature is not None:
            sig_ok = verify_seal_signature(seal.part_sku, seal.batch_code, seal.serial_number, provided_signature)
        if not sig_ok:
            seal.status = 'SUSPECT_TAMPER'
        db.session.commit()

        return {
            'verified': bool(sig_ok and seal.status == 'AUTHENTIC'),
            'status': seal.status,
            'seal': seal.to_dict(),
        }

    @staticmethod
    def create_recall_campaign(payload: dict) -> dict:
        mfg = str(payload.get('manufacturer') or '').strip()
        sku = str(payload.get('part_sku') or '').strip().upper()
        batch = str(payload.get('batch_code') or '').strip().upper()
        reason = str(payload.get('defect_reason') or '').strip()
        sev = str(payload.get('safety_severity') or 'HIGH').strip().upper()
        if len(mfg) < 2 or len(sku) < 3 or len(batch) < 3 or len(reason) < 5:
            raise PartsVaultValidationError("manufacturer, part_sku, batch_code, and defect_reason are required")
        if sev not in ALLOWED_RECALL_SEVERITIES:
            raise PartsVaultValidationError("Invalid safety_severity")

        matching_seals = OemPartAuthenticitySeal.query.filter_by(part_sku=sku, batch_code=batch).all()
        for s in matching_seals:
            s.status = 'RECALLED'

        campaign = ManufacturerRecallCampaign(
            campaign_ref=_gen_ref('RCL'),
            manufacturer=mfg[:80],
            part_sku=sku[:64],
            batch_code=batch[:40],
            defect_reason=reason,
            safety_severity=sev,
            affected_units_flagged=len(matching_seals),
            status='ACTIVE',
        )
        db.session.add(campaign)
        db.session.commit()
        return campaign.to_dict()

    @staticmethod
    def log_refrigerant_handling(payload: dict) -> dict:
        clean = validate_refrigerant_payload(payload)
        bal = evaluate_refrigerant_mass_balance(
            clean['weight_issued_grams'],
            clean['weight_charged_grams'],
            clean['weight_recovered_grams'],
        )
        log = RefrigerantCylTracking(
            log_ref=_gen_ref('REF'),
            technician_id=clean['technician_id'],
            booking_id=clean['booking_id'],
            cylinder_serial=clean['cylinder_serial'],
            refrigerant_type=clean['refrigerant_type'],
            weight_issued_grams=clean['weight_issued_grams'],
            weight_charged_grams=clean['weight_charged_grams'],
            weight_recovered_grams=clean['weight_recovered_grams'],
            unaccounted_loss_grams=bal['unaccounted_loss_grams'],
            compliance_status=bal['compliance_status'],
        )
        db.session.add(log)
        db.session.commit()
        return log.to_dict()

    @staticmethod
    def submit_recall_claim(campaign_id: int, seal_id: int, replacement_cost_inr: float, labor_allowance_inr: float = 350.0) -> dict:
        camp = db.session.get(ManufacturerRecallCampaign, int(campaign_id))
        seal = db.session.get(OemPartAuthenticitySeal, int(seal_id))
        if not camp or not seal:
            raise PartsVaultNotFoundError("Recall campaign or OEM seal not found")
        if replacement_cost_inr <= 0 or labor_allowance_inr < 0:
            raise PartsVaultValidationError("Invalid recall claim amounts")

        total = round(float(replacement_cost_inr) + float(labor_allowance_inr), 2)
        claim = PartRecallClaim(
            claim_ref=_gen_ref('RCLM'),
            campaign_id=camp.id,
            seal_id=seal.id,
            replacement_cost_inr=round(float(replacement_cost_inr), 2),
            labor_allowance_inr=round(float(labor_allowance_inr), 2),
            total_recovery_inr=total,
            status='SUBMITTED',
        )
        db.session.add(claim)
        db.session.commit()
        return claim.to_dict()

    @staticmethod
    def get_compliance_overview() -> dict:
        seals = OemPartAuthenticitySeal.query.order_by(OemPartAuthenticitySeal.id.desc()).all()
        campaigns = ManufacturerRecallCampaign.query.order_by(ManufacturerRecallCampaign.id.desc()).all()
        ref_logs = RefrigerantCylTracking.query.order_by(RefrigerantCylTracking.id.desc()).all()
        return {
            'registered_seals': len(seals),
            'recalled_seals': sum(1 for s in seals if s.status == 'RECALLED'),
            'active_recalls': sum(1 for c in campaigns if c.status == 'ACTIVE'),
            'refrigerant_violations': sum(1 for r in ref_logs if r.compliance_status != 'COMPLIANT'),
            'seals': [s.to_dict() for s in seals[:15]],
            'campaigns': [c.to_dict() for c in campaigns[:10]],
            'refrigerant_logs': [r.to_dict() for r in ref_logs[:15]],
        }
