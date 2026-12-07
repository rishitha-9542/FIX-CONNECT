"""
FIXCONNECT - Technician Safety Gear Business Service
"""

import uuid

from backend.domains.technician_safety_gear.models import (
    PpeSafetyInspection,
    SafetyDispatchLockout,
    TechnicianPpeKit,
    ToolCalibrationLog,
)
from backend.domains.technician_safety_gear.validators import SafetyGearError, validate_kit_payload
from backend.extensions import db


class TechnicianSafetyGearService:

    @staticmethod
    def get_overview() -> dict:
        kits = TechnicianPpeKit.query.order_by(TechnicianPpeKit.id.desc()).limit(50).all()
        locks = SafetyDispatchLockout.query.filter_by(is_active=True).all()
        insps = PpeSafetyInspection.query.order_by(PpeSafetyInspection.id.desc()).limit(50).all()
        return {
            'kpis': {
                'issued_kits': len(kits),
                'active_lockouts': len(locks),
                'failed_inspections': sum(1 for i in insps if not i.passed),
                'compliant_kits': sum(1 for k in kits if k.status == 'COMPLIANT'),
            },
            'kits': [k.to_dict() for k in kits],
            'lockouts': [l.to_dict() for l in locks],
        }

    @staticmethod
    def issue_kit(payload: dict) -> dict:
        data = validate_kit_payload(payload)
        if TechnicianPpeKit.query.filter_by(voltage_tester_serial=data['voltage_tester_serial']).first():
            raise SafetyGearError("Voltage tester serial already registered", 409)
        kit = TechnicianPpeKit(
            kit_ref=f"PPE-{uuid.uuid4().hex[:10].upper()}",
            **data,
            status='COMPLIANT',
        )
        db.session.add(kit)
        db.session.commit()
        return kit.to_dict()

    @staticmethod
    def record_inspection(kit_id: int, gloves_intact: bool, boots_compliant: bool, tester_reading_ok: bool) -> dict:
        kit = db.session.get(TechnicianPpeKit, kit_id)
        if not kit:
            raise SafetyGearError("PPE kit not found", 404)
        passed = bool(gloves_intact and boots_compliant and tester_reading_ok)
        insp = PpeSafetyInspection(
            inspect_ref=f"SFI-{uuid.uuid4().hex[:10].upper()}",
            kit_id=kit.id,
            gloves_intact=bool(gloves_intact),
            boots_compliant=bool(boots_compliant),
            tester_reading_ok=bool(tester_reading_ok),
            passed=passed,
        )
        db.session.add(insp)
        lock_dict = None
        if not passed:
            kit.status = 'LOCKED_OUT'
            lock = SafetyDispatchLockout(
                lock_ref=f"LCK-{uuid.uuid4().hex[:10].upper()}",
                technician_id=kit.technician_id,
                reason="Failed mandatory PPE & electrical safety audit",
                is_active=True,
            )
            db.session.add(lock)
            db.session.flush()
            lock_dict = lock.to_dict()
        db.session.commit()
        return {'inspection': insp.to_dict(), 'kit': kit.to_dict(), 'lockout': lock_dict}

    @staticmethod
    def recalibrate_tool(kit_id: int, lab_name: str, new_expiry_date: str) -> dict:
        kit = db.session.get(TechnicianPpeKit, kit_id)
        if not kit:
            raise SafetyGearError("PPE kit not found", 404)
        if len(str(new_expiry_date or '').strip()) != 10:
            raise SafetyGearError("YYYY-MM-DD new_expiry_date required", 400)
        cal = ToolCalibrationLog(
            cal_ref=f"CAL-{uuid.uuid4().hex[:10].upper()}",
            kit_id=kit.id,
            lab_name=str(lab_name or 'NABL Metrology Lab')[:80],
            new_expiry_date=new_expiry_date,
        )
        kit.calibration_expiry = new_expiry_date
        kit.status = 'COMPLIANT'
        for lk in SafetyDispatchLockout.query.filter_by(technician_id=kit.technician_id, is_active=True).all():
            lk.is_active = False
        db.session.add(cal)
        db.session.commit()
        return {'calibration': cal.to_dict(), 'kit': kit.to_dict()}
