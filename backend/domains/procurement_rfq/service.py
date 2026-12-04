"""
FIXCONNECT - Multi-Vendor Procurement RFQ & Rate Contract Service
"""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import uuid
from typing import Any, Dict, List, Optional

from backend.extensions import db
from backend.domains.procurement_rfq.bidding_engine import (
    compute_landed_total,
    evaluate_contract_variance,
    score_rfq_bids,
)
from backend.domains.procurement_rfq.models import (
    ProcurementBidAward,
    RFQRequisition,
    SupplierRateContract,
    VendorRFQBid,
)
from backend.domains.procurement_rfq.validators import (
    ProcurementRFQError,
    validate_bid_payload,
    validate_rfq_payload,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


class ProcurementRFQService:
    """Service orchestrating RFQ publishing, multi-vendor bid evaluation, awards & rate contracts."""

    @staticmethod
    def create_rfq(payload: Dict[str, Any], *, actor_user_id: int) -> Dict[str, Any]:
        clean = validate_rfq_payload(payload)
        rfq = RFQRequisition(
            rfq_number=_gen_ref('RFQ'),
            title=clean['title'],
            sku=clean['sku'],
            part_description=clean['part_description'],
            quantity_requested=clean['quantity_requested'],
            target_unit_price=clean['target_unit_price'],
            delivery_hub_code=clean['delivery_hub_code'],
            bidding_deadline=clean['bidding_deadline'],
            price_weight_pct=clean['price_weight_pct'],
            lead_time_weight_pct=clean['lead_time_weight_pct'],
            quality_weight_pct=clean['quality_weight_pct'],
            status='OPEN_FOR_BIDS',
            created_by_user_id=actor_user_id,
        )
        db.session.add(rfq)
        db.session.commit()
        return rfq.to_dict()

    @staticmethod
    def submit_bid(rfq_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        rfq = db.session.get(RFQRequisition, rfq_id)
        if not rfq:
            raise ProcurementRFQError("RFQ requisition not found", status_code=404)
        if rfq.status not in ('OPEN_FOR_BIDS', 'EVALUATION'):
            raise ProcurementRFQError(f"RFQ {rfq.rfq_number} is closed for bidding ({rfq.status})", status_code=409)

        clean = validate_bid_payload(payload)
        landed = compute_landed_total(clean['quoted_unit_price'], rfq.quantity_requested, clean['gst_pct'])

        bid = VendorRFQBid(
            bid_ref=_gen_ref('BID'),
            rfq_id=rfq.id,
            vendor_name=clean['vendor_name'],
            vendor_gstin=clean['vendor_gstin'],
            quoted_unit_price=clean['quoted_unit_price'],
            gst_pct=clean['gst_pct'],
            landed_total=landed,
            lead_time_days=clean['lead_time_days'],
            warranty_months=clean['warranty_months'],
            oem_tier=clean['oem_tier'],
            notes=clean['notes'],
            bid_status='SUBMITTED',
        )
        db.session.add(bid)
        db.session.flush()

        # Re-score all bids on the RFQ whenever a quote lands
        ProcurementRFQService._rescore_rfq_bids(rfq)
        db.session.commit()
        return bid.to_dict()

    @staticmethod
    def _rescore_rfq_bids(rfq: RFQRequisition) -> List[VendorRFQBid]:
        all_bids = VendorRFQBid.query.filter_by(rfq_id=rfq.id).all()
        if not all_bids:
            return []
        bid_dicts = [
            {
                'id': b.id,
                'quoted_unit_price': b.quoted_unit_price,
                'lead_time_days': b.lead_time_days,
                'oem_tier': b.oem_tier,
                'warranty_months': b.warranty_months,
            }
            for b in all_bids
        ]
        ranked = score_rfq_bids(
            bid_dicts,
            price_weight_pct=rfq.price_weight_pct,
            lead_time_weight_pct=rfq.lead_time_weight_pct,
            quality_weight_pct=rfq.quality_weight_pct,
        )
        score_map = {item['id']: item['weighted_score'] for item in ranked}
        for b in all_bids:
            b.weighted_score = score_map.get(b.id, 0.0)
        return all_bids

    @staticmethod
    def evaluate_rfq(rfq_id: int) -> Dict[str, Any]:
        rfq = db.session.get(RFQRequisition, rfq_id)
        if not rfq:
            raise ProcurementRFQError("RFQ requisition not found", status_code=404)
        all_bids = ProcurementRFQService._rescore_rfq_bids(rfq)
        if all_bids and rfq.status == 'OPEN_FOR_BIDS':
            rfq.status = 'EVALUATION'
        db.session.commit()

        ranked_bids = sorted(all_bids, key=lambda b: (-b.weighted_score, float(b.quoted_unit_price)))
        return {
            'rfq': rfq.to_dict(),
            'ranked_bids': [b.to_dict() for b in ranked_bids],
        }

    @staticmethod
    def award_bid(rfq_id: int, payload: Dict[str, Any], *, actor_user_id: int) -> Dict[str, Any]:
        rfq = db.session.get(RFQRequisition, rfq_id)
        if not rfq:
            raise ProcurementRFQError("RFQ requisition not found", status_code=404)
        if rfq.status == 'AWARDED':
            raise ProcurementRFQError("RFQ has already been awarded", status_code=409)

        bid_id = int(payload.get('winning_bid_id') or 0)
        winning_bid = db.session.get(VendorRFQBid, bid_id)
        if not winning_bid or winning_bid.rfq_id != rfq.id:
            raise ProcurementRFQError("Winning bid does not belong to this RFQ", status_code=404)

        lock_contract = bool(payload.get('lock_rate_contract', True))
        contract_days = int(payload.get('contract_validity_days') or 180)
        awarded_qty = int(payload.get('awarded_quantity') or rfq.quantity_requested)
        if awarded_qty < 1:
            raise ProcurementRFQError("awarded_quantity must be >= 1")

        total_award_value = (Decimal(str(winning_bid.quoted_unit_price)) * Decimal(awarded_qty)).quantize(Decimal('0.01'))

        award = ProcurementBidAward(
            award_ref=_gen_ref('AWD'),
            rfq_id=rfq.id,
            winning_bid_id=winning_bid.id,
            vendor_name=winning_bid.vendor_name,
            awarded_quantity=awarded_qty,
            awarded_unit_price=winning_bid.quoted_unit_price,
            total_award_value=total_award_value,
            lock_rate_contract=lock_contract,
            justification=str(payload.get('justification') or '').strip() or 'Highest weighted procurement score',
            awarded_by_user_id=actor_user_id,
        )
        db.session.add(award)
        db.session.flush()

        for b in rfq.bids:
            b.bid_status = 'AWARDED' if b.id == winning_bid.id else 'REJECTED'
        rfq.status = 'AWARDED'

        contract_dict = None
        if lock_contract:
            today = date.today()
            contract = SupplierRateContract(
                contract_number=_gen_ref('RC'),
                vendor_name=winning_bid.vendor_name,
                vendor_gstin=winning_bid.vendor_gstin,
                sku=rfq.sku,
                locked_unit_price=winning_bid.quoted_unit_price,
                min_order_qty=max(1, awarded_qty // 4),
                max_order_qty=max(awarded_qty * 4, 100),
                valid_from=today,
                valid_to=today + timedelta(days=contract_days),
                source_award_id=award.id,
                status='ACTIVE',
            )
            db.session.add(contract)
            db.session.flush()
            contract_dict = contract.to_dict()

        db.session.commit()
        return {'award': award.to_dict(), 'rate_contract': contract_dict}

    @staticmethod
    def list_rfqs(*, status: Optional[str] = None) -> List[Dict[str, Any]]:
        query = RFQRequisition.query
        if status:
            query = query.filter_by(status=status.upper())
        rows = query.order_by(RFQRequisition.created_at.desc(), RFQRequisition.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def list_rate_contracts(*, sku: Optional[str] = None) -> List[Dict[str, Any]]:
        query = SupplierRateContract.query
        if sku:
            query = query.filter_by(sku=sku.strip().upper())
        rows = query.order_by(SupplierRateContract.created_at.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def check_spot_quote_against_contract(sku: str, spot_unit_price: Decimal) -> Dict[str, Any]:
        today = date.today()
        contract = (
            SupplierRateContract.query.filter_by(sku=sku.strip().upper(), status='ACTIVE')
            .filter(SupplierRateContract.valid_from <= today, SupplierRateContract.valid_to >= today)
            .order_by(SupplierRateContract.locked_unit_price.asc())
            .first()
        )
        if not contract:
            return {'has_active_contract': False, 'sku': sku.strip().upper()}
        variance = evaluate_contract_variance(spot_unit_price, Decimal(str(contract.locked_unit_price)))
        return {
            'has_active_contract': True,
            'contract': contract.to_dict(),
            **variance,
        }
