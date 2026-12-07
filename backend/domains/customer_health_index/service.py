"""
FIXCONNECT - Customer Health Index Service
"""

import uuid

from backend.domains.customer_health_index.models import (
    ChurnSignalEvent,
    CustomerHealthSnapshot,
    ProactiveRetentionOffer,
    RetentionOutcomeLog,
)
from backend.domains.customer_health_index.validators import (
    CustomerHealthError,
    score_customer_health,
)
from backend.extensions import db


class CustomerHealthService:
    @staticmethod
    def evaluate_customer(customer_id, cancellations_90d=0, nps_rating=8, delayed_visits=0):
        score, tier = score_customer_health(customer_id, cancellations_90d, nps_rating, delayed_visits)
        snapshot = CustomerHealthSnapshot(
            snapshot_ref=f'CHI-{uuid.uuid4().hex[:8].upper()}',
            customer_id=customer_id,
            health_score=score,
            risk_tier=tier,
            cancellations_90d=cancellations_90d,
            nps_rating=nps_rating,
        )
        db.session.add(snapshot)
        db.session.flush()

        signal = None
        if cancellations_90d > 0 or nps_rating <= 5:
            signal = ChurnSignalEvent(
                signal_ref=f'CHS-{uuid.uuid4().hex[:8].upper()}',
                customer_id=customer_id,
                signal_type='REPEAT_CANCEL' if cancellations_90d > 0 else 'LOW_NPS',
                weight_penalty=max(10, cancellations_90d * 18),
            )
            db.session.add(signal)

        offer = None
        if tier == 'HIGH_RISK':
            offer = ProactiveRetentionOffer(
                offer_code=f'SAVE-{uuid.uuid4().hex[:6].upper()}',
                snapshot_id=snapshot.id,
                customer_id=customer_id,
                discount_pct=15.0,
                waived_inspection_fee=True,
                status='ISSUED',
            )
            db.session.add(offer)

        db.session.commit()
        return {
            'snapshot': snapshot.to_dict(),
            'signal': signal.to_dict() if signal else None,
            'offer': offer.to_dict() if offer else None,
        }

    @staticmethod
    def record_outcome(offer_id, retained=True, follow_up_booking_ref=''):
        offer = db.session.get(ProactiveRetentionOffer, offer_id)
        if not offer:
            raise CustomerHealthError('Retention offer not found', status_code=404)
        offer.status = 'REDEEMED' if retained else 'EXPIRED'
        log = RetentionOutcomeLog(
            log_ref=f'CHRL-{uuid.uuid4().hex[:8].upper()}',
            offer_id=offer.id,
            retained=bool(retained),
            follow_up_booking_ref=(follow_up_booking_ref or None),
        )
        db.session.add(log)
        db.session.commit()
        return {'offer': offer.to_dict(), 'outcome': log.to_dict()}

    @staticmethod
    def get_overview():
        snapshots = CustomerHealthSnapshot.query.order_by(CustomerHealthSnapshot.id.desc()).all()
        signals = ChurnSignalEvent.query.order_by(ChurnSignalEvent.id.desc()).limit(50).all()
        offers = ProactiveRetentionOffer.query.order_by(ProactiveRetentionOffer.id.desc()).limit(50).all()
        outcomes = RetentionOutcomeLog.query.order_by(RetentionOutcomeLog.id.desc()).limit(50).all()
        return {
            'snapshots': [s.to_dict() for s in snapshots],
            'signals': [sig.to_dict() for sig in signals],
            'offers': [o.to_dict() for o in offers],
            'outcomes': [out.to_dict() for out in outcomes],
        }
