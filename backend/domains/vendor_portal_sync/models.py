"""
FIXCONNECT - Vendor Portal Sync ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class VendorCatalogItem(db.Model):
    __tablename__ = 'vps_vendor_catalog_items'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    sku_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    vendor_name = db.Column(db.String(100), nullable=False, index=True)
    part_name = db.Column(db.String(120), nullable=False)
    device_category = db.Column(db.String(48), nullable=False, index=True)
    unit_cost_inr = db.Column(db.Float, nullable=False)
    available_qty = db.Column(db.Integer, nullable=False, default=0)
    lead_time_days = db.Column(db.Integer, nullable=False, default=2)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'sku_code': self.sku_code,
            'vendor_name': self.vendor_name,
            'part_name': self.part_name,
            'device_category': self.device_category,
            'unit_cost_inr': round(float(self.unit_cost_inr), 2),
            'available_qty': self.available_qty,
            'lead_time_days': self.lead_time_days,
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class VendorStockReservation(db.Model):
    __tablename__ = 'vps_stock_reservations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    reservation_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    booking_id = db.Column(db.Integer, nullable=False, index=True)
    catalog_item_id = db.Column(
        db.Integer,
        db.ForeignKey('vps_vendor_catalog_items.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )
    qty_reserved = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(24), nullable=False, default='RESERVED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'reservation_ref': self.reservation_ref,
            'booking_id': self.booking_id,
            'catalog_item_id': self.catalog_item_id,
            'qty_reserved': self.qty_reserved,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class PartSubstitutionRule(db.Model):
    __tablename__ = 'vps_substitution_rules'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    rule_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    primary_sku = db.Column(db.String(40), nullable=False, index=True)
    alternate_sku = db.Column(db.String(40), nullable=False)
    price_delta_limit_pct = db.Column(db.Float, nullable=False, default=15.0)
    auto_approve = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'rule_ref': self.rule_ref,
            'primary_sku': self.primary_sku,
            'alternate_sku': self.alternate_sku,
            'price_delta_limit_pct': round(float(self.price_delta_limit_pct), 2),
            'auto_approve': bool(self.auto_approve),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ThreeWayMatchAudit(db.Model):
    __tablename__ = 'vps_three_way_matches'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    match_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    po_number = db.Column(db.String(40), nullable=False, index=True)
    po_amount_inr = db.Column(db.Float, nullable=False)
    grn_amount_inr = db.Column(db.Float, nullable=False)
    invoice_amount_inr = db.Column(db.Float, nullable=False)
    variance_inr = db.Column(db.Float, nullable=False)
    match_status = db.Column(db.String(24), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'match_ref': self.match_ref,
            'po_number': self.po_number,
            'po_amount_inr': round(float(self.po_amount_inr), 2),
            'grn_amount_inr': round(float(self.grn_amount_inr), 2),
            'invoice_amount_inr': round(float(self.invoice_amount_inr), 2),
            'variance_inr': round(float(self.variance_inr), 2),
            'match_status': self.match_status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
