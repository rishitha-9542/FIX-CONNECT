"""
FIXCONNECT - Multi-Vendor Procurement RFQ, Bid Evaluation & Rate Contract ORM Models
"""

from datetime import datetime, timezone
from decimal import Decimal
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


RFQ_STATUSES = ('DRAFT', 'OPEN_FOR_BIDS', 'EVALUATION', 'AWARDED', 'CANCELLED')
OEM_TIERS = ('TIER_1_OEM', 'AUTHORIZED_DIST', 'TIER_2_AFTERMARKET')
BID_STATUSES = ('SUBMITTED', 'SHORTLISTED', 'AWARDED', 'REJECTED', 'WITHDRAWN')
CONTRACT_STATUSES = ('ACTIVE', 'EXPIRED', 'TERMINATED')


class RFQRequisition(db.Model):
    __tablename__ = 'proc_rfq_requisitions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    rfq_number = db.Column(db.String(48), unique=True, nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    sku = db.Column(db.String(60), nullable=False, index=True)
    part_description = db.Column(db.String(180), nullable=False)
    quantity_requested = db.Column(db.Integer, nullable=False)
    target_unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    delivery_hub_code = db.Column(db.String(32), nullable=False, default='VJA-HUB-01')
    bidding_deadline = db.Column(db.Date, nullable=False)
    price_weight_pct = db.Column(db.Integer, nullable=False, default=55)
    lead_time_weight_pct = db.Column(db.Integer, nullable=False, default=25)
    quality_weight_pct = db.Column(db.Integer, nullable=False, default=20)
    status = db.Column(db.Enum(*RFQ_STATUSES, name='rfq_req_statuses'), nullable=False, default='OPEN_FOR_BIDS', index=True)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    bids = db.relationship('VendorRFQBid', backref='rfq', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'rfq_number': self.rfq_number,
            'title': self.title,
            'sku': self.sku,
            'part_description': self.part_description,
            'quantity_requested': self.quantity_requested,
            'target_unit_price': float(self.target_unit_price),
            'delivery_hub_code': self.delivery_hub_code,
            'bidding_deadline': self.bidding_deadline.isoformat() if self.bidding_deadline else None,
            'weights': {
                'price': self.price_weight_pct,
                'lead_time': self.lead_time_weight_pct,
                'quality': self.quality_weight_pct,
            },
            'status': self.status,
            'bid_count': len(self.bids),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class VendorRFQBid(db.Model):
    __tablename__ = 'proc_vendor_bids'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    bid_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    rfq_id = db.Column(
        db.Integer,
        db.ForeignKey('proc_rfq_requisitions.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    vendor_name = db.Column(db.String(120), nullable=False, index=True)
    vendor_gstin = db.Column(db.String(15), nullable=True)
    quoted_unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    gst_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal('18.00'))
    landed_total = db.Column(db.Numeric(12, 2), nullable=False)
    lead_time_days = db.Column(db.Integer, nullable=False)
    warranty_months = db.Column(db.Integer, nullable=False, default=6)
    oem_tier = db.Column(db.Enum(*OEM_TIERS, name='rfq_oem_tiers'), nullable=False, default='AUTHORIZED_DIST')
    weighted_score = db.Column(db.Float, nullable=False, default=0.0)
    bid_status = db.Column(db.Enum(*BID_STATUSES, name='rfq_bid_statuses'), nullable=False, default='SUBMITTED', index=True)
    notes = db.Column(db.Text, nullable=True)
    submitted_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'bid_ref': self.bid_ref,
            'rfq_id': self.rfq_id,
            'vendor_name': self.vendor_name,
            'vendor_gstin': self.vendor_gstin,
            'quoted_unit_price': float(self.quoted_unit_price),
            'gst_pct': float(self.gst_pct),
            'landed_total': float(self.landed_total),
            'lead_time_days': self.lead_time_days,
            'warranty_months': self.warranty_months,
            'oem_tier': self.oem_tier,
            'weighted_score': self.weighted_score,
            'bid_status': self.bid_status,
            'notes': self.notes,
            'submitted_at': self.submitted_at.isoformat() if self.submitted_at else None,
        }


class ProcurementBidAward(db.Model):
    __tablename__ = 'proc_bid_awards'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    award_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    rfq_id = db.Column(
        db.Integer,
        db.ForeignKey('proc_rfq_requisitions.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    winning_bid_id = db.Column(
        db.Integer,
        db.ForeignKey('proc_vendor_bids.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    vendor_name = db.Column(db.String(120), nullable=False)
    awarded_quantity = db.Column(db.Integer, nullable=False)
    awarded_unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    total_award_value = db.Column(db.Numeric(12, 2), nullable=False)
    lock_rate_contract = db.Column(db.Boolean, nullable=False, default=True)
    justification = db.Column(db.Text, nullable=True)
    awarded_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    awarded_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'award_ref': self.award_ref,
            'rfq_id': self.rfq_id,
            'winning_bid_id': self.winning_bid_id,
            'vendor_name': self.vendor_name,
            'awarded_quantity': self.awarded_quantity,
            'awarded_unit_price': float(self.awarded_unit_price),
            'total_award_value': float(self.total_award_value),
            'lock_rate_contract': self.lock_rate_contract,
            'justification': self.justification,
            'awarded_at': self.awarded_at.isoformat() if self.awarded_at else None,
        }


class SupplierRateContract(db.Model):
    __tablename__ = 'proc_rate_contracts'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    contract_number = db.Column(db.String(48), unique=True, nullable=False, index=True)
    vendor_name = db.Column(db.String(120), nullable=False, index=True)
    vendor_gstin = db.Column(db.String(15), nullable=True)
    sku = db.Column(db.String(60), nullable=False, index=True)
    locked_unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    min_order_qty = db.Column(db.Integer, nullable=False, default=1)
    max_order_qty = db.Column(db.Integer, nullable=False, default=1000)
    valid_from = db.Column(db.Date, nullable=False)
    valid_to = db.Column(db.Date, nullable=False)
    source_award_id = db.Column(
        db.Integer,
        db.ForeignKey('proc_bid_awards.id', ondelete='SET NULL'),
        nullable=True,
    )
    status = db.Column(db.Enum(*CONTRACT_STATUSES, name='rfq_contract_statuses'), nullable=False, default='ACTIVE', index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'contract_number': self.contract_number,
            'vendor_name': self.vendor_name,
            'vendor_gstin': self.vendor_gstin,
            'sku': self.sku,
            'locked_unit_price': float(self.locked_unit_price),
            'min_order_qty': self.min_order_qty,
            'max_order_qty': self.max_order_qty,
            'valid_from': self.valid_from.isoformat() if self.valid_from else None,
            'valid_to': self.valid_to.isoformat() if self.valid_to else None,
            'source_award_id': self.source_award_id,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
