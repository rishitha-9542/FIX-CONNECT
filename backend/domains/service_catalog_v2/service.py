"""
FIXCONNECT - Service Catalog v2 Business Service
"""

import uuid

from backend.domains.service_catalog_v2.models import (
    BundlePackageItem,
    CatalogBundleOrder,
    CatalogServicePackage,
    SeasonalServiceBundle,
)
from backend.domains.service_catalog_v2.validators import (
    MAX_INSPECTION_FEE_INR,
    CatalogError,
    compute_bundle_pricing,
)
from backend.extensions import db


class ServiceCatalogV2Service:

    @staticmethod
    def get_overview() -> dict:
        packages = CatalogServicePackage.query.order_by(CatalogServicePackage.id.desc()).limit(50).all()
        bundles = SeasonalServiceBundle.query.order_by(SeasonalServiceBundle.id.desc()).all()
        orders = CatalogBundleOrder.query.order_by(CatalogBundleOrder.id.desc()).limit(50).all()
        return {
            'kpis': {
                'active_packages': sum(1 for p in packages if p.is_active),
                'active_bundles': sum(1 for b in bundles if b.is_active),
                'bundle_orders': len(orders),
                'total_savings_inr': round(sum(float(o.savings_inr) for o in orders), 2),
            },
            'packages': [p.to_dict() for p in packages],
            'bundles': [b.to_dict() for b in bundles],
            'orders': [o.to_dict() for o in orders],
        }

    @staticmethod
    def create_package(payload: dict) -> dict:
        cat = str(payload.get('device_category', '')).upper().strip()
        name = str(payload.get('package_name', '')).strip()
        rate = float(payload.get('base_rate_inr', 0.0))
        insp = float(payload.get('inspection_fee_inr', MAX_INSPECTION_FEE_INR))
        if not cat or len(name) < 3 or rate <= 0:
            raise CatalogError("device_category, package_name, and positive base_rate_inr required", 400)
        if insp < 0 or insp > MAX_INSPECTION_FEE_INR:
            raise CatalogError("inspection_fee_inr cannot exceed INR 199 platform cap", 422)
        code = str(payload.get('package_code', '')).upper().strip() or f"PKG-{cat[:3]}-{uuid.uuid4().hex[:5].upper()}"
        pkg = CatalogServicePackage(
            package_code=code,
            device_category=cat[:48],
            package_name=name[:120],
            base_rate_inr=round(rate, 2),
            inspection_fee_inr=round(insp, 2),
            warranty_days=int(payload.get('warranty_days', 90)),
            is_active=True,
        )
        db.session.add(pkg)
        db.session.commit()
        return pkg.to_dict()

    @staticmethod
    def create_bundle(bundle_name: str, season_tag: str, discount_pct: float, valid_until: str, items: list[dict], bundle_code: str = '') -> dict:
        if len(str(bundle_name or '').strip()) < 3 or not items:
            raise CatalogError("bundle_name and non-empty items required", 400)
        if not (1.0 <= float(discount_pct) <= 50.0):
            raise CatalogError("discount_pct must be between 1 and 50", 422)
        code = str(bundle_code or '').upper().strip() or f"BND-{uuid.uuid4().hex[:6].upper()}"
        bnd = SeasonalServiceBundle(
            bundle_code=code,
            bundle_name=str(bundle_name).strip()[:120],
            season_tag=str(season_tag or 'SUMMER').upper()[:24],
            discount_pct=round(float(discount_pct), 2),
            valid_until=str(valid_until or '2026-12-31')[:10],
            is_active=True,
        )
        db.session.add(bnd)
        db.session.flush()
        for it in items:
            pkg = db.session.get(CatalogServicePackage, int(it['package_id']))
            if not pkg:
                raise CatalogError("Referenced service package not found", 404)
            db.session.add(BundlePackageItem(bundle_id=bnd.id, package_id=pkg.id, qty=max(1, int(it.get('qty', 1)))))
        db.session.commit()
        return bnd.to_dict()

    @staticmethod
    def book_bundle(customer_id: int, bundle_id: int) -> dict:
        if customer_id <= 0:
            raise CatalogError("Positive customer_id required", 400)
        bnd = db.session.get(SeasonalServiceBundle, bundle_id)
        if not bnd or not bnd.is_active:
            raise CatalogError("Active seasonal bundle not found", 404)
        links = BundlePackageItem.query.filter_by(bundle_id=bnd.id).all()
        rates = []
        for lk in links:
            pkg = db.session.get(CatalogServicePackage, lk.package_id)
            if pkg:
                rates.append((pkg.base_rate_inr, lk.qty))
        calc = compute_bundle_pricing(rates, bnd.discount_pct)
        order = CatalogBundleOrder(
            order_ref=f"BORD-{uuid.uuid4().hex[:10].upper()}",
            customer_id=customer_id,
            bundle_id=bnd.id,
            list_total_inr=calc['list_total_inr'],
            savings_inr=calc['savings_inr'],
            net_payable_inr=calc['net_payable_inr'],
        )
        db.session.add(order)
        db.session.commit()
        return {'order': order.to_dict(), 'pricing': calc}
