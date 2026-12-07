"""
FIXCONNECT - Customer Health Index ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class CustomerHealthSnapshot(db.Model):
    __tablename__ = 'chi_health_snapshots'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    snapshot_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    health_score = db.Column(db.Integer, nullable=False)
    risk_tier = db.Column(db.String(24), nullable=False, index=True)
    cancellations_90d = db.Column(db.Integer, nullable=False, default=0)
    nps_rating = db.Column(db.Integer, nullable=False, default=8)
    evaluated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'snapshot_ref': self.snapshot_ref,
            'customer_id': self.customer_id,
            'health_score': self.health_score,
            'risk_tier': self.risk_tier,
            'cancellations_90d': self.cancellations_90d,
            'nps_rating': self.nps_rating,
            'evaluated_at': self.evaluated_at.isoformat() if self.evaluated_at else None,
        }


class ChurnSignalEvent(db.Model):
    __tablename__ = 'chi_churn_signals'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    signal_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    signal_type = db.Column(db.String(40), nullable=False)
    weight_penalty = db.Column(db.Integer, nullable=False)
    recorded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'signal_ref': self.signal_ref,
            'customer_id': self.customer_id,
            'signal_type': self.signal_type,
            'weight_penalty': self.weight_penalty,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
        }


class ProactiveRetentionOffer(db.Model):
    __tablename__ = 'chi_retention_offers'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    offer_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    snapshot_id = db.Column(
        db.Integer,
        db.ForeignKey('chi_health_snapshots.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    discount_pct = db.Column(db.Float, nullable=False, default=15.0)
    waived_inspection_fee = db.Column(db.Boolean, nullable=False, default=True)
    status = db.Column(db.String(24), nullable=False, default='ISSUED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'offer_code': self.offer_code,
            'snapshot_id': self.snapshot_id,
            'customer_id': self.customer_id,
            'discount_pct': round(float(self.discount_pct), 2),
            'waived_inspection_fee': bool(self.waived_inspection_fee),
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class RetentionOutcomeLog(db.Model):
    __tablename__ = 'chi_outcome_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    log_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    offer_id = db.Column(
        db.Integer,
        db.ForeignKey('chi_retention_offers.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    retained = db.Column(db.Boolean, nullable=False)
    follow_up_booking_ref = db.Column(db.String(48), nullable=True)
    logged_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'log_ref': self.log_ref,
            'offer_id': self.offer_id,
            'retained': bool(self.retained),
            'follow_up_booking_ref': self.follow_up_booking_ref,
            'logged_at': self.logged_at.isoformat() if self.logged_at else None,
        }
