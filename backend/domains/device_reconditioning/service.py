"""
FIXCONNECT - Device Reconditioning Business Service
"""

import uuid

from backend.domains.device_reconditioning.models import (
    RefurbishIntakeUnit,
    RefurbishQcCertificate,
    RefurbishResaleListing,
    RefurbishWorkOrder,
)
from backend.domains.device_reconditioning.validators import (
    ReconditioningError,
    compute_resale_economics,
    evaluate_qc_grade,
)
from backend.extensions import db


class DeviceReconditioningService:

    @staticmethod
    def get_overview() -> dict:
        units = RefurbishIntakeUnit.query.order_by(RefurbishIntakeUnit.id.desc()).limit(50).all()
        listings = RefurbishResaleListing.query.order_by(RefurbishResaleListing.id.desc()).limit(50).all()
        return {
            'kpis': {
                'intake_units': len(units),
                'certified_resale': sum(1 for u in units if u.stage == 'CERTIFIED_RESALE'),
                'scrapped_units': sum(1 for u in units if u.stage == 'SCRAPPED'),
                'published_listings': sum(1 for l in listings if l.is_published),
            },
            'units': [u.to_dict() for u in units],
            'listings': [l.to_dict() for l in listings],
        }

    @staticmethod
    def intake_unit(device_category: str, brand_model: str, serial_number: str, acquisition_cost_inr: float) -> dict:
        sn = str(serial_number or '').upper().strip()
        if not device_category or not brand_model or len(sn) < 4:
            raise ReconditioningError("device_category, brand_model, and serial_number (>=4 chars) required", 400)
        if RefurbishIntakeUnit.query.filter_by(serial_number=sn).first():
            raise ReconditioningError(f"Serial '{sn}' already in intake", 409)
        unit = RefurbishIntakeUnit(
            unit_ref=f"DRC-{uuid.uuid4().hex[:10].upper()}",
            device_category=str(device_category).upper().strip()[:48],
            brand_model=str(brand_model).strip()[:100],
            serial_number=sn[:64],
            acquisition_cost_inr=round(float(acquisition_cost_inr), 2),
            stage='INTAKE',
        )
        db.session.add(unit)
        db.session.commit()
        return unit.to_dict()

    @staticmethod
    def record_work_order(unit_id: int, technician_id: int, parts_cost_inr: float, labor_cost_inr: float) -> dict:
        unit = db.session.get(RefurbishIntakeUnit, unit_id)
        if not unit:
            raise ReconditioningError("Intake unit not found", 404)
        wo = RefurbishWorkOrder(
            order_ref=f"RWO-{uuid.uuid4().hex[:10].upper()}",
            unit_id=unit.id,
            technician_id=int(technician_id),
            parts_cost_inr=round(float(parts_cost_inr), 2),
            labor_cost_inr=round(float(labor_cost_inr), 2),
            completed=True,
        )
        unit.stage = 'QC_READY'
        db.session.add(wo)
        db.session.commit()
        return {'work_order': wo.to_dict(), 'unit': unit.to_dict()}

    @staticmethod
    def certify_and_list(unit_id: int, electrical_safety_ok: bool, cosmetic_score: int, target_resale_price_inr: float) -> dict:
        unit = db.session.get(RefurbishIntakeUnit, unit_id)
        if not unit:
            raise ReconditioningError("Intake unit not found", 404)
        grade, warranty_months = evaluate_qc_grade(electrical_safety_ok, cosmetic_score)
        cert = RefurbishQcCertificate(
            cert_ref=f"QCC-{uuid.uuid4().hex[:10].upper()}",
            unit_id=unit.id,
            electrical_safety_ok=bool(electrical_safety_ok),
            cosmetic_score=int(cosmetic_score),
            assigned_grade=grade,
            warranty_months=warranty_months,
        )
        unit.grade = grade
        db.session.add(cert)

        listing_dict = None
        if grade == 'SCRAP':
            unit.stage = 'SCRAPPED'
        else:
            unit.stage = 'CERTIFIED_RESALE'
            wos = RefurbishWorkOrder.query.filter_by(unit_id=unit.id).all()
            total_cost = float(unit.acquisition_cost_inr) + sum(float(w.parts_cost_inr) + float(w.labor_cost_inr) for w in wos)
            econ = compute_resale_economics(total_cost, target_resale_price_inr)
            lst = RefurbishResaleListing(
                listing_ref=f"RLS-{uuid.uuid4().hex[:10].upper()}",
                unit_id=unit.id,
                suggested_price_inr=econ['suggested_price_inr'],
                margin_pct=econ['margin_pct'],
                is_published=True,
            )
            db.session.add(lst)
            db.session.flush()
            listing_dict = lst.to_dict()

        db.session.commit()
        return {'unit': unit.to_dict(), 'certificate': cert.to_dict(), 'listing': listing_dict}
