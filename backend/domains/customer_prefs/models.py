"""
FIXCONNECT - Customer Preferences, Saved Addresses & Household Delegates ORM Models
Tables are strictly prefixed with `cp_`.
"""

from datetime import datetime, timezone
from decimal import Decimal
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


ADDRESS_LABELS = ('HOME', 'OFFICE', 'PARENTS', 'RENTAL_PROPERTY')
MUNICIPAL_ZONES = ('VIJAYAWADA_CORE', 'VIJAYAWADA_PERI_URBAN', 'EXTERNAL_SERVICE_ZONE')
DELEGATE_RELATIONSHIPS = ('SPOUSE', 'PARENT', 'SIBLING', 'TENANT', 'CARETAKER')
PREFERRED_SLOTS = ('MORNING', 'AFTERNOON', 'EVENING')
PREFERRED_LANGUAGES = ('en', 'hi', 'te')


class CustomerSavedAddress(db.Model):
    __tablename__ = 'cp_saved_addresses'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    address_ref = db.Column(db.String(40), unique=True, nullable=False, index=True)
    customer_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    label = db.Column(
        db.Enum(*ADDRESS_LABELS, name='cp_address_labels'),
        nullable=False,
        default='HOME',
        index=True,
    )
    recipient_name = db.Column(db.String(120), nullable=False)
    contact_phone = db.Column(db.String(15), nullable=False)
    street_line = db.Column(db.String(255), nullable=False)
    landmark = db.Column(db.String(160), nullable=True)
    city = db.Column(db.String(100), nullable=False, default='Vijayawada')
    pincode = db.Column(db.String(6), nullable=False, index=True)
    municipal_zone = db.Column(
        db.Enum(*MUNICIPAL_ZONES, name='cp_municipal_zones'),
        nullable=False,
        index=True,
    )
    floor_and_lift_info = db.Column(db.String(160), nullable=True)
    is_default = db.Column(db.Boolean, nullable=False, default=False, index=True)
    active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    templates = db.relationship(
        'BookingPreferenceTemplate',
        backref='address',
        lazy='dynamic',
    )

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'address_ref': self.address_ref,
            'customer_id': self.customer_id,
            'label': self.label,
            'recipient_name': self.recipient_name,
            'contact_phone': self.contact_phone,
            'street_line': self.street_line,
            'landmark': self.landmark,
            'city': self.city,
            'pincode': self.pincode,
            'municipal_zone': self.municipal_zone,
            'floor_and_lift_info': self.floor_and_lift_info,
            'is_default': bool(self.is_default),
            'active': bool(self.active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class HouseholdDelegate(db.Model):
    __tablename__ = 'cp_household_delegates'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    delegate_ref = db.Column(db.String(40), unique=True, nullable=False, index=True)
    customer_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    full_name = db.Column(db.String(120), nullable=False)
    relationship = db.Column(
        db.Enum(*DELEGATE_RELATIONSHIPS, name='cp_delegate_relationships'),
        nullable=False,
    )
    phone = db.Column(db.String(15), nullable=False)
    can_approve_estimates = db.Column(db.Boolean, nullable=False, default=False)
    max_approval_limit_inr = db.Column(
        db.Numeric(10, 2),
        nullable=False,
        default=Decimal('0.00'),
    )
    emergency_contact = db.Column(db.Boolean, nullable=False, default=False)
    verified_otp_flag = db.Column(db.Boolean, nullable=False, default=False)
    active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'delegate_ref': self.delegate_ref,
            'customer_id': self.customer_id,
            'full_name': self.full_name,
            'relationship': self.relationship,
            'phone': self.phone,
            'can_approve_estimates': bool(self.can_approve_estimates),
            'max_approval_limit_inr': float(self.max_approval_limit_inr or Decimal('0.00')),
            'emergency_contact': bool(self.emergency_contact),
            'verified_otp_flag': bool(self.verified_otp_flag),
            'active': bool(self.active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class BookingPreferenceTemplate(db.Model):
    __tablename__ = 'cp_booking_templates'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    template_ref = db.Column(db.String(40), unique=True, nullable=False, index=True)
    customer_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    template_name = db.Column(db.String(120), nullable=False)
    appliance_category = db.Column(db.String(80), nullable=False, index=True)
    preferred_slot = db.Column(
        db.Enum(*PREFERRED_SLOTS, name='cp_preferred_slots'),
        nullable=False,
        default='MORNING',
    )
    address_id = db.Column(
        db.Integer,
        db.ForeignKey('cp_saved_addresses.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    preferred_language = db.Column(
        db.Enum(*PREFERRED_LANGUAGES, name='cp_preferred_languages'),
        nullable=False,
        default='en',
    )
    special_instructions = db.Column(db.Text, nullable=True)
    call_before_arrival = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self, include_address: bool = False) -> dict:
        out = {
            'id': self.id,
            'template_ref': self.template_ref,
            'customer_id': self.customer_id,
            'template_name': self.template_name,
            'appliance_category': self.appliance_category,
            'preferred_slot': self.preferred_slot,
            'address_id': self.address_id,
            'preferred_language': self.preferred_language,
            'special_instructions': self.special_instructions,
            'call_before_arrival': bool(self.call_before_arrival),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        if include_address:
            out['address'] = self.address.to_dict() if self.address else None
        return out
