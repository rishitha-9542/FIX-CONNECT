"""
FIXCONNECT - Digital Warranty Cards ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class DigitalWarrantyPasscard(db.Model):
    __tablename__ = 'dwc_passcards'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    card_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    serial_number = db.Column(db.String(64), nullable=False, index=True)
    appliance_type = db.Column(db.String(32), nullable=False)
    owner_user_id = db.Column(db.Integer, nullable=False, index=True)
    coverage_months = db.Column(db.Integer, nullable=False, default=12)
    qr_token = db.Column(db.String(64), nullable=False, unique=True, index=True)
    status = db.Column(db.String(24), nullable=False, default='ACTIVE', index=True)
    issued_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'card_ref': self.card_ref,
            'serial_number': self.serial_number,
            'appliance_type': self.appliance_type,
            'owner_user_id': self.owner_user_id,
            'coverage_months': self.coverage_months,
            'qr_token': self.qr_token,
            'status': self.status,
            'issued_at': self.issued_at.isoformat() if self.issued_at else None,
        }


class WarrantyTransferRecord(db.Model):
    __tablename__ = 'dwc_transfer_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    transfer_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    card_id = db.Column(
        db.Integer,
        db.ForeignKey('dwc_passcards.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    from_user_id = db.Column(db.Integer, nullable=False)
    to_user_id = db.Column(db.Integer, nullable=False)
    transferred_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'transfer_ref': self.transfer_ref,
            'card_id': self.card_id,
            'from_user_id': self.from_user_id,
            'to_user_id': self.to_user_id,
            'transferred_at': self.transferred_at.isoformat() if self.transferred_at else None,
        }


class WarrantyPreClaimCheck(db.Model):
    __tablename__ = 'dwc_preclaim_checks'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    check_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    card_id = db.Column(
        db.Integer,
        db.ForeignKey('dwc_passcards.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    booking_ref = db.Column(db.String(48), nullable=False)
    is_eligible = db.Column(db.Boolean, nullable=False)
    reason = db.Column(db.String(120), nullable=False)
    checked_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'check_ref': self.check_ref,
            'card_id': self.card_id,
            'booking_ref': self.booking_ref,
            'is_eligible': bool(self.is_eligible),
            'reason': self.reason,
            'checked_at': self.checked_at.isoformat() if self.checked_at else None,
        }


class WarrantyCoveragePerk(db.Model):
    __tablename__ = 'dwc_coverage_perks'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    card_id = db.Column(
        db.Integer,
        db.ForeignKey('dwc_passcards.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    perk_code = db.Column(db.String(40), nullable=False)
    remaining_claims = db.Column(db.Integer, nullable=False, default=2)
    inspection_cap_inr = db.Column(db.Float, nullable=False, default=199.0)

    def to_dict(self):
        return {
            'id': self.id,
            'card_id': self.card_id,
            'perk_code': self.perk_code,
            'remaining_claims': self.remaining_claims,
            'inspection_cap_inr': round(float(self.inspection_cap_inr), 2),
        }
