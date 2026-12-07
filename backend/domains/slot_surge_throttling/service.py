"""
FIXCONNECT - Slot Surge Throttling Service
"""

import uuid
from datetime import datetime, timezone

from backend.domains.slot_surge_throttling.models import (
    HubLoadShedEvent,
    OverflowWaitlistEntry,
    RescheduleIncentiveVoucher,
    SlotCapacityGate,
)
from backend.domains.slot_surge_throttling.validators import (
    RESCHEDULE_VOUCHER_INR,
    SlotThrottleError,
    ZERO_BOOKING_FEE_INR,
    compute_throttle_mode,
    validate_gate_payload,
)
from backend.extensions import db


class SlotSurgeThrottlingService:
    @staticmethod
    def create_gate(hub_code, slot_window, max_bookings=10, booked_count=0):
        hub, window = validate_gate_payload(hub_code, slot_window, max_bookings, booked_count)
        mode = compute_throttle_mode(booked_count, max_bookings)
        gate = SlotCapacityGate(
            gate_ref=f'SST-{uuid.uuid4().hex[:8].upper()}',
            hub_code=hub,
            slot_window=window,
            max_bookings=max_bookings,
            booked_count=booked_count,
            throttle_mode=mode,
        )
        db.session.add(gate)
        db.session.commit()
        return gate.to_dict()

    @staticmethod
    def admit_or_waitlist(gate_id, user_id, booking_ref):
        gate = db.session.get(SlotCapacityGate, gate_id)
        if not gate:
            raise SlotThrottleError('Slot capacity gate not found', status_code=404)
        ref = (booking_ref or '').strip()
        if not ref or not user_id:
            raise SlotThrottleError('Valid user_id and booking_ref are required')

        if gate.booked_count < gate.max_bookings:
            gate.booked_count += 1
            gate.throttle_mode = compute_throttle_mode(gate.booked_count, gate.max_bookings)
            gate.updated_at = datetime.now(timezone.utc)
            db.session.commit()
            return {'admitted': True, 'gate': gate.to_dict(), 'waitlist': None, 'voucher': None}

        gate.throttle_mode = 'SHED_LOAD'
        gate.updated_at = datetime.now(timezone.utc)
        waitlist = OverflowWaitlistEntry(
            waitlist_ref=f'SSW-{uuid.uuid4().hex[:8].upper()}',
            gate_id=gate.id,
            user_id=user_id,
            booking_ref=ref,
            status='QUEUED',
        )
        db.session.add(waitlist)
        db.session.flush()

        voucher = RescheduleIncentiveVoucher(
            voucher_code=f'FLEX-{uuid.uuid4().hex[:6].upper()}',
            waitlist_id=waitlist.id,
            user_id=user_id,
            discount_inr=RESCHEDULE_VOUCHER_INR,
            booking_fee_inr=ZERO_BOOKING_FEE_INR,
            redeemed=False,
        )
        shed_event = HubLoadShedEvent(
            event_ref=f'SSE-{uuid.uuid4().hex[:8].upper()}',
            gate_id=gate.id,
            reason=f'Slot overflow {gate.booked_count}/{gate.max_bookings} for {gate.slot_window}',
            triggered_by='AUTO_THROTTLE',
        )
        db.session.add(voucher)
        db.session.add(shed_event)
        db.session.commit()
        return {
            'admitted': False,
            'gate': gate.to_dict(),
            'waitlist': waitlist.to_dict(),
            'voucher': voucher.to_dict(),
            'load_shed_event': shed_event.to_dict(),
        }

    @staticmethod
    def get_overview():
        gates = SlotCapacityGate.query.order_by(SlotCapacityGate.id.desc()).all()
        waitlist = OverflowWaitlistEntry.query.order_by(OverflowWaitlistEntry.id.desc()).limit(50).all()
        vouchers = RescheduleIncentiveVoucher.query.order_by(RescheduleIncentiveVoucher.id.desc()).limit(50).all()
        events = HubLoadShedEvent.query.order_by(HubLoadShedEvent.id.desc()).limit(50).all()
        return {
            'gates': [g.to_dict() for g in gates],
            'waitlist': [w.to_dict() for w in waitlist],
            'vouchers': [v.to_dict() for v in vouchers],
            'load_shed_events': [e.to_dict() for e in events],
        }
