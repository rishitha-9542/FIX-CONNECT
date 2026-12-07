"""
FIXCONNECT - Vendor Portal Sync Business Service
"""

import uuid

from backend.domains.vendor_portal_sync.models import (
    PartSubstitutionRule,
    ThreeWayMatchAudit,
    VendorCatalogItem,
    VendorStockReservation,
)
from backend.domains.vendor_portal_sync.reconciliation_engine import (
    evaluate_three_way_match,
    is_substitution_acceptable,
)
from backend.domains.vendor_portal_sync.validators import (
    VendorSyncError,
    validate_catalog_payload,
    validate_three_way_payload,
)
from backend.extensions import db


class VendorPortalSyncService:

    @staticmethod
    def get_overview() -> dict:
        items = VendorCatalogItem.query.order_by(VendorCatalogItem.id.desc()).limit(50).all()
        reservations = VendorStockReservation.query.order_by(VendorStockReservation.id.desc()).limit(50).all()
        subs = PartSubstitutionRule.query.order_by(PartSubstitutionRule.id.desc()).limit(50).all()
        matches = ThreeWayMatchAudit.query.order_by(ThreeWayMatchAudit.id.desc()).limit(50).all()

        return {
            'kpis': {
                'active_skus': sum(1 for i in items if i.is_active),
                'total_units_available': sum(i.available_qty for i in items if i.is_active),
                'active_reservations': sum(1 for r in reservations if r.status == 'RESERVED'),
                'held_invoices': sum(1 for m in matches if m.match_status == 'HOLD_FOR_REVIEW'),
                'substitution_rules': len(subs),
            },
            'catalog_items': [i.to_dict() for i in items],
            'reservations': [r.to_dict() for r in reservations],
            'substitution_rules': [s.to_dict() for s in subs],
            'three_way_matches': [m.to_dict() for m in matches],
        }

    @staticmethod
    def upsert_catalog_item(payload: dict) -> dict:
        data = validate_catalog_payload(payload)
        existing = VendorCatalogItem.query.filter_by(sku_code=data['sku_code']).first()
        if existing:
            existing.vendor_name = data['vendor_name']
            existing.part_name = data['part_name']
            existing.device_category = data['device_category']
            existing.unit_cost_inr = data['unit_cost_inr']
            existing.available_qty = data['available_qty']
            existing.lead_time_days = data['lead_time_days']
            existing.is_active = data['is_active']
            db.session.commit()
            return existing.to_dict()

        item = VendorCatalogItem(**data)
        db.session.add(item)
        db.session.commit()
        return item.to_dict()

    @staticmethod
    def add_substitution_rule(primary_sku: str, alternate_sku: str, delta_limit_pct: float = 15.0, auto_approve: bool = True) -> dict:
        p_sku = str(primary_sku or '').upper().strip()
        a_sku = str(alternate_sku or '').upper().strip()
        if not p_sku or not a_sku or p_sku == a_sku:
            raise VendorSyncError("Distinct primary_sku and alternate_sku are required", 400)
        rule = PartSubstitutionRule(
            rule_ref=f"SUBR-{uuid.uuid4().hex[:8].upper()}",
            primary_sku=p_sku,
            alternate_sku=a_sku,
            price_delta_limit_pct=round(float(delta_limit_pct), 2),
            auto_approve=bool(auto_approve),
        )
        db.session.add(rule)
        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def reserve_stock(booking_id: int, sku_code: str, qty: int) -> dict:
        if booking_id <= 0 or qty <= 0:
            raise VendorSyncError("booking_id and qty must be positive", 400)
        item = VendorCatalogItem.query.filter_by(sku_code=str(sku_code).upper().strip(), is_active=True).first()
        if not item:
            raise VendorSyncError("Requested SKU not found in vendor catalog", 404)

        chosen_item = item
        substituted_from = None
        if item.available_qty < qty:
            rules = PartSubstitutionRule.query.filter_by(primary_sku=item.sku_code, auto_approve=True).all()
            for r in rules:
                alt = VendorCatalogItem.query.filter_by(sku_code=r.alternate_sku, is_active=True).first()
                if alt and alt.available_qty >= qty and is_substitution_acceptable(item.unit_cost_inr, alt.unit_cost_inr, r.price_delta_limit_pct):
                    chosen_item = alt
                    substituted_from = item.sku_code
                    break
            else:
                raise VendorSyncError(f"Insufficient stock for {item.sku_code} (available={item.available_qty}) and no valid substitute", 422)

        chosen_item.available_qty -= qty
        resv = VendorStockReservation(
            reservation_ref=f"RSV-{uuid.uuid4().hex[:10].upper()}",
            booking_id=booking_id,
            catalog_item_id=chosen_item.id,
            qty_reserved=qty,
            status='RESERVED',
        )
        db.session.add(resv)
        db.session.commit()
        return {
            'reservation': resv.to_dict(),
            'fulfilled_sku': chosen_item.sku_code,
            'substituted_from': substituted_from,
        }

    @staticmethod
    def release_reservation(reservation_id: int) -> dict:
        resv = db.session.get(VendorStockReservation, reservation_id)
        if not resv:
            raise VendorSyncError("Reservation not found", 404)
        if resv.status != 'RESERVED':
            raise VendorSyncError(f"Reservation is already {resv.status}", 422)
        item = db.session.get(VendorCatalogItem, resv.catalog_item_id)
        if item:
            item.available_qty += resv.qty_reserved
        resv.status = 'RELEASED'
        db.session.commit()
        return resv.to_dict()

    @staticmethod
    def run_three_way_match(payload: dict) -> dict:
        data = validate_three_way_payload(payload)
        evaluation = evaluate_three_way_match(
            data['po_amount_inr'],
            data['grn_amount_inr'],
            data['invoice_amount_inr'],
        )
        audit = ThreeWayMatchAudit(
            match_ref=f"3WM-{uuid.uuid4().hex[:10].upper()}",
            po_number=data['po_number'],
            po_amount_inr=data['po_amount_inr'],
            grn_amount_inr=data['grn_amount_inr'],
            invoice_amount_inr=data['invoice_amount_inr'],
            variance_inr=evaluation['variance_inr'],
            match_status=evaluation['match_status'],
        )
        db.session.add(audit)
        db.session.commit()
        return {'audit': audit.to_dict(), 'evaluation': evaluation}
