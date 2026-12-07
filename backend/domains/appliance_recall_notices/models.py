"""
FIXCONNECT - Appliance Recall Notices ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class OemRecallBulletin(db.Model):
    __tablename__ = 'rec_oem_bulletins'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    bulletin_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    manufacturer = db.Column(db.String(64), nullable=False, index=True)
    device_category = db.Column(db.String(48), nullable=False, index=True)
    model_pattern = db.Column(db.String(64), nullable=False)
    serial_prefix = db.Column(db.String(24), nullable=False)
    defect_hazard = db.Column(db.String(160), nullable=False)
    zero_fee_remedy = db.Column(db.Boolean, nullable=False, default=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'bulletin_code': self.bulletin_code,
            'manufacturer': self.manufacturer,
            'device_category': self.device_category,
            'model_pattern': self.model_pattern,
            'serial_prefix': self.serial_prefix,
            'defect_hazard': self.defect_hazard,
            'zero_fee_remedy': bool(self.zero_fee_remedy),
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class RecalledCustomerAsset(db.Model):
    __tablename__ = 'rec_affected_assets'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    match_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    bulletin_id = db.Column(
        db.Integer,
        db.ForeignKey('rec_oem_bulletins.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    serial_number = db.Column(db.String(64), nullable=False, index=True)
    status = db.Column(db.String(24), nullable=False, default='NOTIFIED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'match_ref': self.match_ref,
            'bulletin_id': self.bulletin_id,
            'customer_id': self.customer_id,
            'serial_number': self.serial_number,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class RecallSafetyDispatch(db.Model):
    __tablename__ = 'rec_campaign_dispatches'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    dispatch_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    asset_id = db.Column(
        db.Integer,
        db.ForeignKey('rec_affected_assets.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    booking_fee_inr = db.Column(db.Float, nullable=False, default=0.0)
    inspection_fee_inr = db.Column(db.Float, nullable=False, default=0.0)
    remedy_notes = db.Column(db.String(180), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'dispatch_ref': self.dispatch_ref,
            'asset_id': self.asset_id,
            'booking_fee_inr': round(float(self.booking_fee_inr), 2),
            'inspection_fee_inr': round(float(self.inspection_fee_inr), 2),
            'remedy_notes': self.remedy_notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class OemRecallClaim(db.Model):
    __tablename__ = 'rec_oem_reimbursements'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    claim_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    bulletin_id = db.Column(
        db.Integer,
        db.ForeignKey('rec_oem_bulletins.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    units_remedied = db.Column(db.Integer, nullable=False)
    claim_amount_inr = db.Column(db.Float, nullable=False)
    settled = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'claim_ref': self.claim_ref,
            'bulletin_id': self.bulletin_id,
            'units_remedied': self.units_remedied,
            'claim_amount_inr': round(float(self.claim_amount_inr), 2),
            'settled': bool(self.settled),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
