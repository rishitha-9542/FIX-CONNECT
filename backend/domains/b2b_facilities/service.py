"""
FIXCONNECT - B2B Facilities Business Service
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import uuid

from backend.extensions import db
from backend.models import Technician, User
from backend.domains.b2b_facilities.billing_engine import (
    compute_sla_breach_credit,
    consolidate_work_orders_invoice,
    evaluate_credit_exposure,
    export_ar_aging_csv,
)
from backend.domains.b2b_facilities.models import (
    ASSET_HEALTH_STATUSES,
    B2BAccount,
    B2BConsolidatedInvoice,
    B2B_SLA_TIERS,
    CommercialWorkOrder,
    FacilityAsset,
    FacilitySite,
    INDUSTRY_SECTORS,
    SITE_CRITICALITY_TIERS,
    WORK_ORDER_PRIORITIES,
    WORK_ORDER_TYPES,
)
from backend.domains.b2b_facilities.pm_planner import (
    auto_schedule_due_pm_work_orders,
    compute_wo_sla_deadline,
)
from backend.domains.b2b_facilities.validators import (
    B2BConflictError,
    B2BNotFoundError,
    B2BStateError,
    B2BValidationError,
    parse_iso_date,
    parse_money,
    validate_account_transition,
    validate_code,
    validate_email,
    validate_enum,
    validate_gstin_pan,
    validate_period,
    validate_phone,
    validate_pincode,
    validate_state,
    validate_work_order_transition,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _get_account(account_id: int) -> B2BAccount:
    acc = db.session.get(B2BAccount, account_id)
    if not acc:
        raise B2BNotFoundError(f"B2B account {account_id} not found.")
    return acc


def _get_site(site_id: int) -> FacilitySite:
    site = db.session.get(FacilitySite, site_id)
    if not site:
        raise B2BNotFoundError(f"Facility site {site_id} not found.")
    return site


class B2BFacilitiesService:
    """Service layer for commercial B2B facility contracts, assets, WOs, and GST billing."""

    @staticmethod
    def create_account(payload: dict) -> dict:
        if not isinstance(payload, dict):
            raise B2BValidationError("JSON object required.")
        code = validate_code(payload.get('account_code'), 'account_code')
        if B2BAccount.query.filter_by(account_code=code).first():
            raise B2BConflictError(f"Account code '{code}' already exists.")

        company = str(payload.get('company_name') or '').strip()
        if len(company) < 3 or len(company) > 180:
            raise B2BValidationError("company_name must be 3-180 characters.")

        sector = validate_enum(payload.get('industry_sector'), INDUSTRY_SECTORS, 'industry_sector')
        gstin, pan = validate_gstin_pan(payload.get('gstin'), payload.get('pan_number'))
        email = validate_email(payload.get('billing_email'))
        address = str(payload.get('billing_address') or '').strip()
        if len(address) < 8:
            raise B2BValidationError("billing_address must be at least 8 characters.")

        credit_limit = parse_money(payload.get('credit_limit', '250000.00'), 'credit_limit', Decimal('1000.00'))
        terms = int(payload.get('payment_terms_days', 30))
        if terms not in (15, 30, 45, 60):
            raise B2BValidationError("payment_terms_days must be 15, 30, 45, or 60.")

        sla_tier = validate_enum(payload.get('sla_tier'), B2B_SLA_TIERS, 'sla_tier', default='STANDARD_24H')
        mgr_id = payload.get('account_manager_user_id')
        if mgr_id is not None and not db.session.get(User, int(mgr_id)):
            raise B2BValidationError(f"account_manager_user_id {mgr_id} does not exist.")

        acc = B2BAccount(
            account_code=code,
            company_name=company,
            industry_sector=sector,
            gstin=gstin,
            pan_number=pan,
            billing_email=email,
            billing_address=address,
            credit_limit=credit_limit,
            payment_terms_days=terms,
            sla_tier=sla_tier,
            status='ACTIVE',
            account_manager_user_id=int(mgr_id) if mgr_id is not None else None,
        )
        db.session.add(acc)
        db.session.commit()
        return acc.to_dict()

    @staticmethod
    def list_accounts(status: str | None = None) -> list[dict]:
        query = B2BAccount.query
        if status:
            query = query.filter_by(status=status.strip().upper())
        return [a.to_dict() for a in query.order_by(B2BAccount.id.desc()).all()]

    @staticmethod
    def get_account_detail(account_id: int) -> dict:
        acc = _get_account(account_id)
        data = acc.to_dict(include_sites=True)
        invs = B2BConsolidatedInvoice.query.filter_by(account_id=acc.id).all()
        data['credit_exposure'] = evaluate_credit_exposure(acc, invs)
        data['recent_invoices'] = [i.to_dict() for i in invs[-10:]]
        return data

    @staticmethod
    def update_account_status(account_id: int, next_status: str) -> dict:
        acc = _get_account(account_id)
        acc.status = validate_account_transition(acc.status, next_status)
        acc.updated_at = _utcnow()
        db.session.commit()
        return acc.to_dict()

    @staticmethod
    def add_site(account_id: int, payload: dict) -> dict:
        acc = _get_account(account_id)
        if acc.status == 'TERMINATED':
            raise B2BStateError("Cannot add sites to a TERMINATED account.")
        site_code = validate_code(payload.get('site_code'), 'site_code')
        if FacilitySite.query.filter_by(site_code=site_code).first():
            raise B2BConflictError(f"Site code '{site_code}' already exists.")
        name = str(payload.get('site_name') or '').strip()
        city = str(payload.get('city') or '').strip()
        if len(name) < 3 or len(city) < 2:
            raise B2BValidationError("site_name (>=3 chars) and city (>=2 chars) are required.")
        site = FacilitySite(
            account_id=acc.id,
            site_code=site_code,
            site_name=name,
            city=city,
            state_code=validate_state(payload.get('state_code')),
            pincode=validate_pincode(payload.get('pincode')),
            address=str(payload.get('address') or '').strip() or city,
            contact_name=str(payload.get('contact_name') or '').strip() or 'Site Manager',
            contact_phone=validate_phone(payload.get('contact_phone')),
            criticality_tier=validate_enum(payload.get('criticality_tier'), SITE_CRITICALITY_TIERS, 'criticality_tier', default='TIER_2'),
        )
        db.session.add(site)
        db.session.commit()
        return site.to_dict()

    @staticmethod
    def register_asset(site_id: int, payload: dict) -> dict:
        site = _get_site(site_id)
        tag = validate_code(payload.get('asset_tag'), 'asset_tag')
        if FacilityAsset.query.filter_by(asset_tag=tag).first():
            raise B2BConflictError(f"Asset tag '{tag}' already exists.")

        eq_type = str(payload.get('equipment_type') or '').strip().upper()
        mfg = str(payload.get('manufacturer') or '').strip()
        model = str(payload.get('model_number') or '').strip()
        serial = str(payload.get('serial_number') or '').strip().upper()
        if not eq_type or not mfg or not model or len(serial) < 4:
            raise B2BValidationError("equipment_type, manufacturer, model_number, and serial_number (>=4 chars) are required.")

        installed = parse_iso_date(payload.get('installed_on'), 'installed_on')
        warranty = parse_iso_date(payload['warranty_expires_on'], 'warranty_expires_on') if payload.get('warranty_expires_on') else None
        last_srv = parse_iso_date(payload['last_serviced_on'], 'last_serviced_on') if payload.get('last_serviced_on') else None
        interval = int(payload.get('pm_interval_days', 90))
        if interval < 7 or interval > 730:
            raise B2BValidationError("pm_interval_days must be between 7 and 730.")

        health = validate_enum(payload.get('health_status'), ASSET_HEALTH_STATUSES, 'health_status', default='OPERATIONAL')
        asset = FacilityAsset(
            site_id=site.id,
            asset_tag=tag,
            equipment_type=eq_type,
            manufacturer=mfg,
            model_number=model,
            serial_number=serial,
            capacity_rating=str(payload.get('capacity_rating') or '')[:60] or None,
            installed_on=installed,
            warranty_expires_on=warranty,
            pm_interval_days=interval,
            last_serviced_on=last_srv,
            health_status=health,
        )
        db.session.add(asset)
        db.session.commit()
        return asset.to_dict()

    @staticmethod
    def create_work_order(payload: dict, actor_user_id: int | None = None) -> dict:
        site = _get_site(int(payload.get('site_id')))
        acc = site.account
        if acc.status != 'ACTIVE':
            raise B2BStateError(f"Account '{acc.account_code}' must be ACTIVE to open work orders (current: {acc.status}).")

        invs = B2BConsolidatedInvoice.query.filter_by(account_id=acc.id).all()
        exposure = evaluate_credit_exposure(acc, invs)
        if exposure['exceeds_limit']:
            raise B2BStateError(f"Credit limit exceeded for '{acc.account_code}': outstanding Rs {exposure['current_outstanding']}.")

        asset_id = payload.get('asset_id')
        if asset_id is not None:
            asset = db.session.get(FacilityAsset, int(asset_id))
            if not asset or asset.site_id != site.id:
                raise B2BValidationError(f"Asset {asset_id} does not belong to site {site.id}.")

        work_type = validate_enum(payload.get('work_type'), WORK_ORDER_TYPES, 'work_type')
        priority = validate_enum(payload.get('priority'), WORK_ORDER_PRIORITIES, 'priority', default='MEDIUM')
        scope = str(payload.get('scope_summary') or '').strip()
        if len(scope) < 5:
            raise B2BValidationError("scope_summary must be at least 5 characters.")

        now = _utcnow()
        wo = CommercialWorkOrder(
            work_order_number=f"WO-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}",
            account_id=acc.id,
            site_id=site.id,
            asset_id=int(asset_id) if asset_id is not None else None,
            work_type=work_type,
            priority=priority,
            scope_summary=scope,
            status='OPEN',
            sla_due_at=compute_wo_sla_deadline(now, acc.sla_tier, priority),
            labor_amount=parse_money(payload.get('labor_amount', '0.00'), 'labor_amount'),
            parts_amount=parse_money(payload.get('parts_amount', '0.00'), 'parts_amount'),
            created_by_user_id=actor_user_id,
            created_at=now,
            updated_at=now,
        )
        db.session.add(wo)
        db.session.commit()
        return wo.to_dict()

    @staticmethod
    def transition_work_order(wo_id: int, payload: dict) -> dict:
        wo = db.session.get(CommercialWorkOrder, wo_id)
        if not wo:
            raise B2BNotFoundError(f"Work order {wo_id} not found.")

        target = validate_work_order_transition(wo.status, payload.get('status'))
        if target == 'ASSIGNED':
            tech_id = payload.get('technician_id')
            if not tech_id or not db.session.get(Technician, int(tech_id)):
                raise B2BValidationError("Valid technician_id is required when transitioning to ASSIGNED.")
            wo.assigned_technician_id = int(tech_id)
        elif target == 'VERIFIED_DONE':
            now = _utcnow()
            if payload.get('labor_amount') is not None:
                wo.labor_amount = parse_money(payload['labor_amount'], 'labor_amount')
            if payload.get('parts_amount') is not None:
                wo.parts_amount = parse_money(payload['parts_amount'], 'parts_amount')
            force_breach = bool(payload.get('force_sla_breached', False))
            wo.completed_at = now
            wo.sla_breached = force_breach or (wo.sla_due_at is not None and now > wo.sla_due_at)
            wo.sla_penalty_credit = compute_sla_breach_credit(wo.labor_amount, wo.sla_breached)
            if wo.asset_id:
                asset = db.session.get(FacilityAsset, wo.asset_id)
                if asset:
                    asset.last_serviced_on = now.date()
                    asset.health_status = 'OPERATIONAL'

        wo.status = target
        wo.updated_at = _utcnow()
        db.session.commit()
        return wo.to_dict()

    @staticmethod
    def list_work_orders(account_id: int | None = None, status: str | None = None) -> list[dict]:
        query = CommercialWorkOrder.query
        if account_id is not None:
            query = query.filter_by(account_id=account_id)
        if status:
            query = query.filter_by(status=status.strip().upper())
        return [w.to_dict() for w in query.order_by(CommercialWorkOrder.id.desc()).all()]

    @staticmethod
    def run_pm_planner(account_id: int | None = None, actor_user_id: int | None = None) -> dict:
        return auto_schedule_due_pm_work_orders(account_id=account_id, actor_user_id=actor_user_id)

    @staticmethod
    def generate_consolidated_invoice(account_id: int, billing_period_raw: str) -> dict:
        acc = _get_account(account_id)
        period = validate_period(billing_period_raw)

        verified_wos = CommercialWorkOrder.query.filter_by(
            account_id=acc.id,
            status='VERIFIED_DONE',
            invoice_id=None,
        ).all()
        if not verified_wos:
            raise B2BStateError(f"No unbilled VERIFIED_DONE work orders found for account {acc.account_code}.")

        calc = consolidate_work_orders_invoice(acc.gstin, verified_wos)
        due_day = _utcnow().date() + timedelta(days=int(acc.payment_terms_days or 30))
        inv = B2BConsolidatedInvoice(
            invoice_number=f"B2B-{acc.account_code}-{period.replace('-', '')}-{uuid.uuid4().hex[:4].upper()}",
            account_id=acc.id,
            billing_period=period,
            work_order_count=calc['work_order_count'],
            gross_subtotal=calc['gross_subtotal'],
            sla_credit_total=calc['sla_credit_total'],
            taxable_value=calc['taxable_value'],
            cgst_amount=calc['cgst_amount'],
            sgst_amount=calc['sgst_amount'],
            igst_amount=calc['igst_amount'],
            tds_deductible_194c=calc['tds_deductible_194c'],
            net_payable=calc['net_payable'],
            due_date=due_day,
            status='ISSUED',
            paid_amount=Decimal('0.00'),
        )
        db.session.add(inv)
        db.session.flush()

        for wo in verified_wos:
            wo.status = 'INVOICED'
            wo.invoice_id = inv.id

        all_invs = B2BConsolidatedInvoice.query.filter_by(account_id=acc.id).all()
        exposure = evaluate_credit_exposure(acc, all_invs)
        if exposure['exceeds_limit'] and acc.status == 'ACTIVE':
            acc.status = 'CREDIT_HOLD'

        db.session.commit()
        res = inv.to_dict()
        res['credit_exposure'] = exposure
        res['account_status'] = acc.status
        return res

    @staticmethod
    def record_invoice_payment(invoice_id: int, amount_raw) -> dict:
        inv = db.session.get(B2BConsolidatedInvoice, invoice_id)
        if not inv:
            raise B2BNotFoundError(f"B2B invoice {invoice_id} not found.")
        amt = parse_money(amount_raw, 'amount', Decimal('0.01'))
        new_paid = Decimal(str(inv.paid_amount or 0)) + amt
        if new_paid > Decimal(str(inv.net_payable or 0)):
            raise B2BValidationError("Payment exceeds invoice net_payable.")

        inv.paid_amount = new_paid
        inv.status = 'PAID' if new_paid >= Decimal(str(inv.net_payable)) else 'PARTIALLY_PAID'

        acc = inv.account
        all_invs = B2BConsolidatedInvoice.query.filter_by(account_id=acc.id).all()
        exposure = evaluate_credit_exposure(acc, all_invs)
        if not exposure['exceeds_limit'] and acc.status == 'CREDIT_HOLD':
            acc.status = 'ACTIVE'

        db.session.commit()
        res = inv.to_dict()
        res['account_status'] = acc.status
        return res

    @staticmethod
    def export_aging_csv(account_id: int | None = None) -> str:
        query = B2BConsolidatedInvoice.query
        if account_id is not None:
            query = query.filter_by(account_id=account_id)
        return export_ar_aging_csv(query.order_by(B2BConsolidatedInvoice.id.asc()).all())

    @staticmethod
    def analytics_overview() -> dict:
        accounts = B2BAccount.query.all()
        wos = CommercialWorkOrder.query.all()
        invs = B2BConsolidatedInvoice.query.all()
        total_billed = sum((float(i.net_payable or 0) for i in invs), 0.0)
        total_paid = sum((float(i.paid_amount or 0) for i in invs), 0.0)
        return {
            'total_accounts': len(accounts),
            'active_accounts': sum(1 for a in accounts if a.status == 'ACTIVE'),
            'credit_hold_accounts': sum(1 for a in accounts if a.status == 'CREDIT_HOLD'),
            'total_sites': FacilitySite.query.count(),
            'total_assets': FacilityAsset.query.count(),
            'open_work_orders': sum(1 for w in wos if w.status in ('OPEN', 'ASSIGNED', 'IN_PROGRESS')),
            'sla_breached_work_orders': sum(1 for w in wos if w.sla_breached),
            'total_net_billed': round(total_billed, 2),
            'total_ar_outstanding': round(max(0.0, total_billed - total_paid), 2),
        }
