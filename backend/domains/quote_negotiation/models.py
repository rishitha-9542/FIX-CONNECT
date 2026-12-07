"""
FIXCONNECT - Multi-Option Quote Negotiation & Revision Ledger ORM Models
Tables: qn_package_bundles, qn_option_tiers, qn_counter_offers, qn_lock_revisions.
Supports OEM vs Certified Aftermarket vs Eco-Refurbished tier quoting,
multi-round counter-offers with margin floor guardrails, 18% GST & ₹0 booking /
₹199 doorstep inspection fee protection, and immutable lock revision ledger.
"""

from datetime import datetime, timezone
from decimal import Decimal

from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


TIER_CODES = (
    'OEM',
    'CERTIFIED_AFTERMARKET',
    'ECO_REFURBISHED',
)

BUNDLE_STATUSES = (
    'OPEN',
    'NEGOTIATING',
    'LOCKED',
    'DEFERRED_INSPECTION_ONLY',
    'REJECTED',
    'EXPIRED',
)

TIER_STATUSES = (
    'AVAILABLE',
    'NEGOTIATING',
    'LOCKED',
    'DEFERRED',
    'REJECTED',
)

COUNTER_OFFER_STATUSES = (
    'PENDING',
    'ACCEPTED',
    'COUNTERED',
    'REJECTED',
    'EXPIRED',
)

FEASIBILITY_GRADES = (
    'AUTO_RECOMMENDED',
    'REQUIRES_TECH_REVIEW',
    'BELOW_MARGIN_FLOOR',
)

REVISION_EVENT_TYPES = (
    'BUNDLE_CREATED',
    'COUNTER_SUBMITTED',
    'COUNTER_ACCEPTED',
    'COUNTER_REVISED',
    'COUNTER_REJECTED',
    'TIER_LOCKED',
    'DEFERRED_INSPECTION_ONLY',
    'BUNDLE_REJECTED',
    'BUNDLE_EXPIRED',
)


class QuotePackageBundle(db.Model):
    __tablename__ = 'qn_package_bundles'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    bundle_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    booking_id = db.Column(
        db.String(20),
        db.ForeignKey('bookings.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    customer_id = db.Column(
        db.Integer,
        db.ForeignKey('customers.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )
    technician_id = db.Column(
        db.Integer,
        db.ForeignKey('technicians.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )
    appliance_category = db.Column(db.String(80), nullable=False)
    diagnosis_summary = db.Column(db.Text, nullable=False)
    parts_count = db.Column(db.Integer, nullable=False, default=1)
    booking_fee_inr = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('0.00'))
    inspection_fee_inr = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('199.00'))
    gst_rate_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal('18.00'))
    status = db.Column(db.String(32), nullable=False, default='OPEN', index=True)
    locked_tier_id = db.Column(db.Integer, nullable=True, index=True)
    locked_total_inr = db.Column(db.Numeric(12, 2), nullable=True)
    locked_gst_inr = db.Column(db.Numeric(12, 2), nullable=True)
    final_payable_inr = db.Column(db.Numeric(12, 2), nullable=True)
    active_revision_no = db.Column(db.Integer, nullable=False, default=1)
    max_negotiation_rounds = db.Column(db.Integer, nullable=False, default=3)
    expires_at = db.Column(db.DateTime, nullable=False, index=True)
    locked_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    tiers = db.relationship(
        'QuoteOptionTier',
        backref='bundle',
        lazy='dynamic',
        cascade='all, delete-orphan',
        order_by='QuoteOptionTier.id.asc()',
    )
    counter_offers = db.relationship(
        'QuoteCounterOffer',
        backref='bundle',
        lazy='dynamic',
        cascade='all, delete-orphan',
        order_by='QuoteCounterOffer.id.desc()',
    )
    revisions = db.relationship(
        'QuoteLockRevision',
        backref='bundle',
        lazy='dynamic',
        cascade='all, delete-orphan',
        order_by='QuoteLockRevision.revision_no.asc()',
    )

    def to_dict(
        self,
        include_tiers: bool = True,
        include_counter_offers: bool = False,
        include_revisions: bool = False,
        include_cogs: bool = False,
    ) -> dict:
        payload = {
            'id': self.id,
            'bundle_ref': self.bundle_ref,
            'booking_id': self.booking_id,
            'customer_id': self.customer_id,
            'technician_id': self.technician_id,
            'appliance_category': self.appliance_category,
            'diagnosis_summary': self.diagnosis_summary,
            'parts_count': int(self.parts_count or 1),
            'booking_fee_inr': float(self.booking_fee_inr or 0),
            'inspection_fee_inr': float(self.inspection_fee_inr or 199),
            'gst_rate_pct': float(self.gst_rate_pct or 18),
            'status': self.status,
            'locked_tier_id': self.locked_tier_id,
            'locked_total_inr': float(self.locked_total_inr) if self.locked_total_inr is not None else None,
            'locked_gst_inr': float(self.locked_gst_inr) if self.locked_gst_inr is not None else None,
            'final_payable_inr': float(self.final_payable_inr) if self.final_payable_inr is not None else None,
            'active_revision_no': int(self.active_revision_no or 1),
            'max_negotiation_rounds': int(self.max_negotiation_rounds or 3),
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'locked_at': self.locked_at.isoformat() if self.locked_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_tiers:
            payload['tiers'] = [t.to_dict(include_cogs=include_cogs) for t in self.tiers.all()]
        if include_counter_offers:
            payload['counter_offers'] = [
                c.to_dict(include_cogs=include_cogs) for c in self.counter_offers.all()
            ]
        if include_revisions:
            payload['revisions'] = [r.to_dict() for r in self.revisions.all()]
        return payload


class QuoteOptionTier(db.Model):
    __tablename__ = 'qn_option_tiers'
    __table_args__ = (
        db.UniqueConstraint('bundle_id', 'tier_code', name='uq_qn_bundle_tier_code'),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tier_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    bundle_id = db.Column(
        db.Integer,
        db.ForeignKey('qn_package_bundles.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    tier_code = db.Column(db.String(32), nullable=False, index=True)
    tier_label = db.Column(db.String(80), nullable=False)
    parts_description = db.Column(db.Text, nullable=False)
    parts_count = db.Column(db.Integer, nullable=False, default=1)
    warranty_days = db.Column(db.Integer, nullable=False, default=90)
    estimated_turnaround_hours = db.Column(db.Integer, nullable=False, default=24)
    base_parts_cost_inr = db.Column(db.Numeric(12, 2), nullable=False)
    bundle_discount_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal('0.00'))
    bundle_discount_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    net_parts_cost_inr = db.Column(db.Numeric(12, 2), nullable=False)
    labor_cost_inr = db.Column(db.Numeric(12, 2), nullable=False)
    counter_discount_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    taxable_subtotal_inr = db.Column(db.Numeric(12, 2), nullable=False)
    gst_rate_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal('18.00'))
    gst_amount_inr = db.Column(db.Numeric(12, 2), nullable=False)
    gross_repair_total_inr = db.Column(db.Numeric(12, 2), nullable=False)
    inspection_offset_inr = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('199.00'))
    net_payable_inr = db.Column(db.Numeric(12, 2), nullable=False)
    wholesale_cogs_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    margin_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    margin_pct = db.Column(db.Float, nullable=False, default=0.0)
    is_recommended = db.Column(db.Boolean, nullable=False, default=False)
    status = db.Column(db.String(24), nullable=False, default='AVAILABLE', index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    counter_offers = db.relationship(
        'QuoteCounterOffer',
        backref='tier',
        lazy='dynamic',
        cascade='all, delete-orphan',
        order_by='QuoteCounterOffer.id.desc()',
    )

    def to_dict(self, include_cogs: bool = False) -> dict:
        data = {
            'id': self.id,
            'tier_ref': self.tier_ref,
            'bundle_id': self.bundle_id,
            'tier_code': self.tier_code,
            'tier_label': self.tier_label,
            'parts_description': self.parts_description,
            'parts_count': int(self.parts_count or 1),
            'warranty_days': int(self.warranty_days or 0),
            'estimated_turnaround_hours': int(self.estimated_turnaround_hours or 24),
            'base_parts_cost_inr': float(self.base_parts_cost_inr or 0),
            'bundle_discount_pct': float(self.bundle_discount_pct or 0),
            'bundle_discount_inr': float(self.bundle_discount_inr or 0),
            'net_parts_cost_inr': float(self.net_parts_cost_inr or 0),
            'labor_cost_inr': float(self.labor_cost_inr or 0),
            'counter_discount_inr': float(self.counter_discount_inr or 0),
            'taxable_subtotal_inr': float(self.taxable_subtotal_inr or 0),
            'gst_rate_pct': float(self.gst_rate_pct or 18),
            'gst_amount_inr': float(self.gst_amount_inr or 0),
            'gross_repair_total_inr': float(self.gross_repair_total_inr or 0),
            'inspection_offset_inr': float(self.inspection_offset_inr or 0),
            'net_payable_inr': float(self.net_payable_inr or 0),
            'is_recommended': bool(self.is_recommended),
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_cogs:
            data['wholesale_cogs_inr'] = float(self.wholesale_cogs_inr or 0)
            data['margin_inr'] = float(self.margin_inr or 0)
            data['margin_pct'] = round(float(self.margin_pct or 0.0), 2)
        return data


class QuoteCounterOffer(db.Model):
    __tablename__ = 'qn_counter_offers'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    offer_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    bundle_id = db.Column(
        db.Integer,
        db.ForeignKey('qn_package_bundles.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    tier_id = db.Column(
        db.Integer,
        db.ForeignKey('qn_option_tiers.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    round_number = db.Column(db.Integer, nullable=False, default=1)
    initiated_by_role = db.Column(db.String(20), nullable=False)
    actor_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    original_subtotal_inr = db.Column(db.Numeric(12, 2), nullable=False)
    proposed_subtotal_inr = db.Column(db.Numeric(12, 2), nullable=False)
    requested_discount_pct = db.Column(db.Numeric(5, 2), nullable=False)
    proposed_gst_inr = db.Column(db.Numeric(12, 2), nullable=False)
    proposed_gross_total_inr = db.Column(db.Numeric(12, 2), nullable=False)
    proposed_net_payable_inr = db.Column(db.Numeric(12, 2), nullable=False)
    projected_margin_inr = db.Column(db.Numeric(12, 2), nullable=False)
    projected_margin_pct = db.Column(db.Float, nullable=False)
    feasibility_grade = db.Column(db.String(32), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='PENDING', index=True)
    customer_note = db.Column(db.Text, nullable=True)
    technician_response_note = db.Column(db.Text, nullable=True)
    responded_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
    )
    responded_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self, include_cogs: bool = False) -> dict:
        data = {
            'id': self.id,
            'offer_ref': self.offer_ref,
            'bundle_id': self.bundle_id,
            'tier_id': self.tier_id,
            'round_number': int(self.round_number or 1),
            'initiated_by_role': self.initiated_by_role,
            'actor_user_id': self.actor_user_id,
            'original_subtotal_inr': float(self.original_subtotal_inr or 0),
            'proposed_subtotal_inr': float(self.proposed_subtotal_inr or 0),
            'requested_discount_pct': float(self.requested_discount_pct or 0),
            'proposed_gst_inr': float(self.proposed_gst_inr or 0),
            'proposed_gross_total_inr': float(self.proposed_gross_total_inr or 0),
            'proposed_net_payable_inr': float(self.proposed_net_payable_inr or 0),
            'feasibility_grade': self.feasibility_grade,
            'status': self.status,
            'customer_note': self.customer_note,
            'technician_response_note': self.technician_response_note,
            'responded_by_user_id': self.responded_by_user_id,
            'responded_at': self.responded_at.isoformat() if self.responded_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        if include_cogs:
            data['projected_margin_inr'] = float(self.projected_margin_inr or 0)
            data['projected_margin_pct'] = round(float(self.projected_margin_pct or 0.0), 2)
        return data


class QuoteLockRevision(db.Model):
    __tablename__ = 'qn_lock_revisions'
    __table_args__ = (
        db.UniqueConstraint('bundle_id', 'revision_no', name='uq_qn_bundle_revision_no'),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    revision_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    bundle_id = db.Column(
        db.Integer,
        db.ForeignKey('qn_package_bundles.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    tier_id = db.Column(
        db.Integer,
        db.ForeignKey('qn_option_tiers.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    revision_no = db.Column(db.Integer, nullable=False)
    event_type = db.Column(db.String(40), nullable=False, index=True)
    actor_role = db.Column(db.String(20), nullable=False)
    actor_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
    )
    selected_tier_code = db.Column(db.String(32), nullable=True)
    taxable_subtotal_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    gst_amount_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    inspection_fee_inr = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('199.00'))
    inspection_offset_inr = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('0.00'))
    final_payable_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    margin_leakage_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    lock_hash = db.Column(db.String(64), nullable=False, index=True)
    snapshot_json = db.Column(db.Text, nullable=False)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'revision_ref': self.revision_ref,
            'bundle_id': self.bundle_id,
            'tier_id': self.tier_id,
            'revision_no': int(self.revision_no or 1),
            'event_type': self.event_type,
            'actor_role': self.actor_role,
            'actor_user_id': self.actor_user_id,
            'selected_tier_code': self.selected_tier_code,
            'taxable_subtotal_inr': float(self.taxable_subtotal_inr or 0),
            'gst_amount_inr': float(self.gst_amount_inr or 0),
            'inspection_fee_inr': float(self.inspection_fee_inr or 199),
            'inspection_offset_inr': float(self.inspection_offset_inr or 0),
            'final_payable_inr': float(self.final_payable_inr or 0),
            'margin_leakage_inr': float(self.margin_leakage_inr or 0),
            'lock_hash': self.lock_hash,
            'snapshot_json': self.snapshot_json,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
