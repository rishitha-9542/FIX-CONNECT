"""
FIXCONNECT - Serialized Spare-Part Custody, Van Trunk Stock & Quarantine Service
"""

from datetime import date, datetime, timedelta, timezone
import uuid
from typing import Any, Dict, List, Optional

from backend.extensions import db
from backend.models import User
from backend.domains.parts_serialization.models import (
    PartCustodyEvent,
    QuarantineDefectHold,
    SerializedPartUnit,
    VanTrunkAllocation,
)
from backend.domains.parts_serialization.traceability_engine import (
    MAX_VAN_ACTIVE_SERIAL_CAP,
    can_transition_unit,
    compute_warranty_expiry,
    mint_gs1_serial_identity,
    verify_barcode_authenticity,
)
from backend.domains.parts_serialization.validators import (
    PartsSerializationError,
    validate_disposition_payload,
    validate_mint_batch_payload,
    validate_quarantine_payload,
    validate_van_issue_payload,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


class PartsSerializationService:
    """Transactional custody tracking from warehouse GS1 minting -> van trunk -> booking install or quarantine."""

    @staticmethod
    def mint_serialized_batch(payload: Dict[str, Any], *, actor_user_id: int) -> List[Dict[str, Any]]:
        clean = validate_mint_batch_payload(payload)
        year = date.today().year
        units: List[SerializedPartUnit] = []

        for offset in range(clean['quantity']):
            seq = clean['start_sequence'] + offset
            gs1 = mint_gs1_serial_identity(
                sku=clean['sku'],
                batch_number=clean['batch_number'],
                sequence=seq,
                year=year,
            )
            serial_unique = f"{clean['sku'][:6]}-{gs1['batch_number'][:8]}-{gs1['serial_number']}"
            if SerializedPartUnit.query.filter_by(serial_number=serial_unique).first():
                raise PartsSerializationError(f"Duplicate serial_number '{serial_unique}' in batch", status_code=409)

            unit = SerializedPartUnit(
                serial_number=serial_unique,
                composite_barcode_text=gs1['composite_barcode_text'],
                gtin_14=gs1['gtin_14'],
                code128_checksum=int(gs1['code128_checksum']),
                sku=clean['sku'],
                part_name=clean['part_name'],
                batch_number=clean['batch_number'],
                warehouse_code=clean['warehouse_code'],
                custody_holder_type='WAREHOUSE',
                unit_cost=clean['unit_cost'],
                status='IN_DEPOT',
            )
            db.session.add(unit)
            db.session.flush()

            db.session.add(
                PartCustodyEvent(
                    event_ref=_gen_ref('PCE'),
                    serialized_unit_id=unit.id,
                    event_type='MINTED_IN_DEPOT',
                    from_location='OEM_RECEIVING',
                    to_location=clean['warehouse_code'],
                    actor_user_id=actor_user_id,
                    notes=f"GS1 minted (checksum={unit.code128_checksum})",
                )
            )
            units.append(unit)

        db.session.commit()
        return [u.to_dict() for u in units]

    @staticmethod
    def verify_scan(unit_id: int, *, scanned_raw_string: str, actor_user_id: int) -> Dict[str, Any]:
        unit = db.session.get(SerializedPartUnit, unit_id)
        if not unit:
            raise PartsSerializationError("Serialized unit not found", status_code=404)
        res = verify_barcode_authenticity(scanned_raw_string, expected_sku=unit.sku)
        db.session.add(
            PartCustodyEvent(
                event_ref=_gen_ref('SCN'),
                serialized_unit_id=unit.id,
                event_type='SCANNED_VERIFY',
                from_location=unit.custody_holder_type,
                to_location=unit.custody_holder_type,
                actor_user_id=actor_user_id,
                notes=f"Scan verdict: {res.get('status')}",
            )
        )
        db.session.commit()
        return {'unit': unit.to_dict(), 'scan_verification': res}

    @staticmethod
    def issue_to_van(unit_id: int, payload: Dict[str, Any], *, actor_user_id: int) -> Dict[str, Any]:
        unit = db.session.get(SerializedPartUnit, unit_id)
        if not unit:
            raise PartsSerializationError("Serialized unit not found", status_code=404)
        if not can_transition_unit(unit.status, 'IN_VAN_STOCK'):
            raise PartsSerializationError(f"Unit {unit.serial_number} cannot move to van stock from {unit.status}", status_code=409)

        clean = validate_van_issue_payload(payload)
        tech = db.session.get(User, clean['technician_id'])
        if not tech:
            raise PartsSerializationError("Target technician not found", status_code=404)

        active_van_count = VanTrunkAllocation.query.filter_by(
            technician_id=clean['technician_id'],
            status='ACTIVE_ON_VAN',
        ).count()
        if active_van_count >= MAX_VAN_ACTIVE_SERIAL_CAP:
            raise PartsSerializationError(
                f"Technician already carries max trunk allocation cap ({MAX_VAN_ACTIVE_SERIAL_CAP} units)",
                status_code=409,
            )

        alloc = VanTrunkAllocation(
            allocation_ref=_gen_ref('VAN'),
            technician_id=clean['technician_id'],
            van_code=clean['van_code'],
            serialized_unit_id=unit.id,
            max_hold_days=clean['max_hold_days'],
            due_return_at=date.today() + timedelta(days=clean['max_hold_days']),
            status='ACTIVE_ON_VAN',
        )
        unit.custody_holder_type = 'TECHNICIAN_VAN'
        unit.assigned_technician_id = clean['technician_id']
        unit.status = 'IN_VAN_STOCK'

        db.session.add(alloc)
        db.session.add(
            PartCustodyEvent(
                event_ref=_gen_ref('PCE'),
                serialized_unit_id=unit.id,
                event_type='ISSUED_TO_VAN',
                from_location=unit.warehouse_code,
                to_location=clean['van_code'],
                actor_user_id=actor_user_id,
                notes=f"Issued to tech #{clean['technician_id']}",
            )
        )
        db.session.commit()
        return {'unit': unit.to_dict(), 'allocation': alloc.to_dict()}

    @staticmethod
    def consume_on_booking(
        unit_id: int,
        payload: Dict[str, Any],
        *,
        actor_user_id: int,
        actor_role: str,
    ) -> Dict[str, Any]:
        unit = db.session.get(SerializedPartUnit, unit_id)
        if not unit:
            raise PartsSerializationError("Serialized unit not found", status_code=404)
        if actor_role != 'admin' and unit.assigned_technician_id != actor_user_id:
            raise PartsSerializationError("Forbidden: serialized part is not in your van custody", status_code=403)
        if not can_transition_unit(unit.status, 'CONSUMED_ON_JOB'):
            raise PartsSerializationError(f"Unit must be IN_VAN_STOCK to install (current: {unit.status})", status_code=409)

        booking_id = str(payload.get('booking_id') or '').strip()
        if not booking_id:
            raise PartsSerializationError("booking_id is required")
        warranty_months = int(payload.get('warranty_months') or 6)

        now = _utcnow()
        unit.status = 'CONSUMED_ON_JOB'
        unit.custody_holder_type = 'CUSTOMER_INSTALLED'
        unit.installed_booking_id = booking_id[:40]
        unit.warranty_expiry_date = compute_warranty_expiry(date.today(), warranty_months)

        active_alloc = VanTrunkAllocation.query.filter_by(
            serialized_unit_id=unit.id,
            status='ACTIVE_ON_VAN',
        ).first()
        if active_alloc:
            active_alloc.status = 'CONSUMED'
            active_alloc.returned_or_consumed_at = now

        db.session.add(
            PartCustodyEvent(
                event_ref=_gen_ref('PCE'),
                serialized_unit_id=unit.id,
                event_type='INSTALLED_ON_BOOKING',
                from_location='TECHNICIAN_VAN',
                to_location=f"BOOKING:{booking_id}",
                actor_user_id=actor_user_id,
                booking_id=booking_id[:40],
                notes=f"Installed with {warranty_months}m spare warranty",
            )
        )
        db.session.commit()
        return unit.to_dict()

    @staticmethod
    def quarantine_unit(
        unit_id: int,
        payload: Dict[str, Any],
        *,
        actor_user_id: int,
        actor_role: str,
    ) -> Dict[str, Any]:
        unit = db.session.get(SerializedPartUnit, unit_id)
        if not unit:
            raise PartsSerializationError("Serialized unit not found", status_code=404)
        if actor_role != 'admin' and unit.assigned_technician_id != actor_user_id:
            raise PartsSerializationError("Forbidden: unit is outside your custody", status_code=403)
        if not can_transition_unit(unit.status, 'QUARANTINED'):
            raise PartsSerializationError(f"Cannot quarantine unit in status {unit.status}", status_code=409)

        clean = validate_quarantine_payload(payload)
        hold = QuarantineDefectHold(
            quarantine_ref=_gen_ref('QRN'),
            serialized_unit_id=unit.id,
            defect_category=clean['defect_category'],
            batch_recall_flag=clean['batch_recall_flag'],
            severity=clean['severity'],
            disposition='PENDING_QC',
            reason_notes=clean['reason_notes'],
            quarantined_by_user_id=actor_user_id,
        )
        prev = unit.custody_holder_type
        unit.custody_holder_type = 'QUARANTINE'
        unit.status = 'QUARANTINED'

        active_alloc = VanTrunkAllocation.query.filter_by(
            serialized_unit_id=unit.id,
            status='ACTIVE_ON_VAN',
        ).first()
        if active_alloc:
            active_alloc.status = 'RETURNED_TO_DEPOT'
            active_alloc.returned_or_consumed_at = _utcnow()

        db.session.add(hold)
        db.session.add(
            PartCustodyEvent(
                event_ref=_gen_ref('PCE'),
                serialized_unit_id=unit.id,
                event_type='MOVED_TO_QUARANTINE',
                from_location=prev,
                to_location='QUARANTINE_CAGE',
                actor_user_id=actor_user_id,
                notes=f"{clean['defect_category']} ({clean['severity']})",
            )
        )
        db.session.commit()
        return {'unit': unit.to_dict(), 'quarantine_hold': hold.to_dict()}

    @staticmethod
    def resolve_quarantine(hold_id: int, payload: Dict[str, Any], *, admin_user_id: int) -> Dict[str, Any]:
        hold = db.session.get(QuarantineDefectHold, hold_id)
        if not hold:
            raise PartsSerializationError("Quarantine hold not found", status_code=404)
        if hold.disposition != 'PENDING_QC':
            raise PartsSerializationError(f"Quarantine hold already resolved as {hold.disposition}", status_code=409)

        disp = validate_disposition_payload(payload)
        unit = db.session.get(SerializedPartUnit, hold.serialized_unit_id)
        hold.disposition = disp
        hold.resolved_by_user_id = admin_user_id
        hold.resolved_at = _utcnow()

        if disp == 'RELEASED_GOOD':
            unit.status = 'IN_DEPOT'
            unit.custody_holder_type = 'WAREHOUSE'
        elif disp == 'RETURN_TO_OEM_RMA':
            unit.status = 'RETURNED_TO_VENDOR'
            unit.custody_holder_type = 'QUARANTINE'
        else:
            unit.status = 'RETURNED_TO_VENDOR'
            unit.custody_holder_type = 'SCRAPPED'

        db.session.commit()
        return {'quarantine_hold': hold.to_dict(), 'unit': unit.to_dict()}

    @staticmethod
    def list_units(
        *,
        technician_id: Optional[int] = None,
        status: Optional[str] = None,
        sku: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = SerializedPartUnit.query
        if technician_id is not None:
            query = query.filter_by(assigned_technician_id=technician_id)
        if status:
            query = query.filter_by(status=status.upper())
        if sku:
            query = query.filter_by(sku=sku.strip().upper())
        rows = query.order_by(SerializedPartUnit.created_at.desc(), SerializedPartUnit.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_unit_trace(serial_or_id: str) -> Dict[str, Any]:
        if serial_or_id.isdigit():
            unit = db.session.get(SerializedPartUnit, int(serial_or_id))
        else:
            unit = SerializedPartUnit.query.filter_by(serial_number=serial_or_id.strip().upper()).first()
        if not unit:
            raise PartsSerializationError("Serialized unit not found", status_code=404)
        return {
            'unit': unit.to_dict(),
            'custody_timeline': [e.to_dict() for e in unit.events],
            'quarantine_holds': [h.to_dict() for h in unit.quarantine_holds],
        }
