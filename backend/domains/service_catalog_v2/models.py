"""
FIXCONNECT - Service Catalog v2 ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class CatalogServicePackage(db.Model):
    __tablename__ = 'cat_service_packages'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    package_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    device_category = db.Column(db.String(48), nullable=False, index=True)
    package_name = db.Column(db.String(120), nullable=False)
    base_rate_inr = db.Column(db.Float, nullable=False)
    inspection_fee_inr = db.Column(db.Float, nullable=False, default=199.0)
    warranty_days = db.Column(db.Integer, nullable=False, default=90)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'package_code': self.package_code,
            'device_category': self.device_category,
            'package_name': self.package_name,
            'base_rate_inr': round(float(self.base_rate_inr), 2),
            'inspection_fee_inr': round(float(self.inspection_fee_inr), 2),
            'warranty_days': self.warranty_days,
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class SeasonalServiceBundle(db.Model):
    __tablename__ = 'cat_seasonal_bundles'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    bundle_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    bundle_name = db.Column(db.String(120), nullable=False)
    season_tag = db.Column(db.String(24), nullable=False, default='SUMMER')
    discount_pct = db.Column(db.Float, nullable=False, default=15.0)
    valid_until = db.Column(db.String(10), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            'id': self.id,
            'bundle_code': self.bundle_code,
            'bundle_name': self.bundle_name,
            'season_tag': self.season_tag,
            'discount_pct': round(float(self.discount_pct), 2),
            'valid_until': self.valid_until,
            'is_active': bool(self.is_active),
        }


class BundlePackageItem(db.Model):
    __tablename__ = 'cat_bundle_items'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    bundle_id = db.Column(
        db.Integer,
        db.ForeignKey('cat_seasonal_bundles.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    package_id = db.Column(
        db.Integer,
        db.ForeignKey('cat_service_packages.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )
    qty = db.Column(db.Integer, nullable=False, default=1)

    def to_dict(self):
        return {'id': self.id, 'bundle_id': self.bundle_id, 'package_id': self.package_id, 'qty': self.qty}


class CatalogBundleOrder(db.Model):
    __tablename__ = 'cat_bundle_quotes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    order_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    bundle_id = db.Column(
        db.Integer,
        db.ForeignKey('cat_seasonal_bundles.id', ondelete='RESTRICT'),
        nullable=False,
    )
    list_total_inr = db.Column(db.Float, nullable=False)
    savings_inr = db.Column(db.Float, nullable=False)
    net_payable_inr = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'order_ref': self.order_ref,
            'customer_id': self.customer_id,
            'bundle_id': self.bundle_id,
            'list_total_inr': round(float(self.list_total_inr), 2),
            'savings_inr': round(float(self.savings_inr), 2),
            'net_payable_inr': round(float(self.net_payable_inr), 2),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
