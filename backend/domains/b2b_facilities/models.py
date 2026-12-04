"""
FIXCONNECT - B2B Enterprise Facility Management ORM Models
Models commercial accounts, multi-site facilities, registered industrial/commercial
assets, SLA-backed commercial work orders, and consolidated GST monthly invoices.
"""

from datetime import datetime, timezone
from decimal import Decimal
from backend.extensions import db


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


INDUSTRY_SECTORS = (
    'HOSPITALITY',
    'HEALTHCARE',
    'COLD_CHAIN',
    'RETAIL_CHAIN',
    'CORPORATE_CAMPUS',
    'MANUFACTURING',
)
B2B_SLA_TIERS = ('STANDARD_24H', 'PRIORITY_8H', 'CRITICAL_4H')
B2B_ACCOUNT_STATUSES = ('ONBOARDING', 'ACTIVE', 'CREDIT_HOLD', 'TERMINATED')
SITE_CRITICALITY_TIERS = ('TIER_1', 'TIER_2', 'TIER_3')
ASSET_HEALTH_STATUSES = ('OPERATIONAL', 'DEGRADED', 'CRITICAL_DOWN', 'DECOMMISSIONED')
WORK_ORDER_TYPES = ('PREVENTIVE_PM', 'BREAKDOWN', 'EMERGENCY_SLA', 'RETROFIT')
WORK_ORDER_PRIORITIES = ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')
WORK_ORDER_STATUSES = ('OPEN', 'ASSIGNED', 'IN_PROGRESS', 'VERIFIED_DONE', 'INVOICED', 'CANCELLED')
B2B_INVOICE_STATUSES = ('ISSUED', 'PARTIALLY_PAID', 'PAID', 'OVERDUE')


class B2BAccount(db.Model):
    __tablename__ = 'b2b_accounts'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    account_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    company_name = db.Column(db.String(180), nullable=False)
    industry_sector = db.Column(db.Enum(*INDUSTRY_SECTORS, name='b2b_sectors'), nullable=False, index=True)
    gstin = db.Column(db.String(15), nullable=False)
    pan_number = db.Column(db.String(10), nullable=False)
    billing_email = db.Column(db.String(180), nullable=False)
    billing_address = db.Column(db.Text, nullable=False)
    credit_limit = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('250000.00'))
    payment_terms_days = db.Column(db.Integer, nullable=False, default=30)
    sla_tier = db.Column(db.Enum(*B2B_SLA_TIERS, name='b2b_sla_tiers'), nullable=False, default='STANDARD_24H')
    status = db.Column(
        db.Enum(*B2B_ACCOUNT_STATUSES, name='b2b_account_statuses'),
        nullable=False,
        default='ACTIVE',
        index=True,
    )
    account_manager_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    created_at = db.Column(db.DateTime, default=_utcnow_naive, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow_naive, onupdate=_utcnow_naive, nullable=False)

    sites = db.relationship('FacilitySite', backref='account', lazy='dynamic', cascade='all, delete-orphan')
    work_orders = db.relationship('CommercialWorkOrder', backref='account', lazy='dynamic')
    invoices = db.relationship('B2BConsolidatedInvoice', backref='account', lazy='dynamic')

    def to_dict(self, include_sites: bool = False) -> dict:
        out = {
            'id': self.id,
            'account_code': self.account_code,
            'company_name': self.company_name,
            'industry_sector': self.industry_sector,
            'gstin': self.gstin,
            'pan_number': self.pan_number,
            'billing_email': self.billing_email,
            'billing_address': self.billing_address,
            'credit_limit': float(self.credit_limit or 0),
            'payment_terms_days': self.payment_terms_days,
            'sla_tier': self.sla_tier,
            'status': self.status,
            'account_manager_user_id': self.account_manager_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_sites:
            out['sites'] = [s.to_dict(include_assets=True) for s in self.sites.all()]
        return out


class FacilitySite(db.Model):
    __tablename__ = 'facility_sites'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    account_id = db.Column(db.Integer, db.ForeignKey('b2b_accounts.id', ondelete='CASCADE'), nullable=False, index=True)
    site_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    site_name = db.Column(db.String(160), nullable=False)
    city = db.Column(db.String(100), nullable=False, index=True)
    state_code = db.Column(db.String(4), nullable=False, index=True)
    pincode = db.Column(db.String(6), nullable=False, index=True)
    address = db.Column(db.Text, nullable=False)
    contact_name = db.Column(db.String(120), nullable=False)
    contact_phone = db.Column(db.String(20), nullable=False)
    criticality_tier = db.Column(
        db.Enum(*SITE_CRITICALITY_TIERS, name='site_criticality_tiers'),
        nullable=False,
        default='TIER_2',
    )
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=_utcnow_naive, nullable=False)

    assets = db.relationship('FacilityAsset', backref='site', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self, include_assets: bool = False) -> dict:
        out = {
            'id': self.id,
            'account_id': self.account_id,
            'site_code': self.site_code,
            'site_name': self.site_name,
            'city': self.city,
            'state_code': self.state_code,
            'pincode': self.pincode,
            'address': self.address,
            'contact_name': self.contact_name,
            'contact_phone': self.contact_phone,
            'criticality_tier': self.criticality_tier,
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        if include_assets:
            out['assets'] = [a.to_dict() for a in self.assets.all()]
        return out


class FacilityAsset(db.Model):
    __tablename__ = 'facility_assets'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    site_id = db.Column(db.Integer, db.ForeignKey('facility_sites.id', ondelete='CASCADE'), nullable=False, index=True)
    asset_tag = db.Column(db.String(50), unique=True, nullable=False, index=True)
    equipment_type = db.Column(db.String(80), nullable=False, index=True)
    manufacturer = db.Column(db.String(100), nullable=False)
    model_number = db.Column(db.String(100), nullable=False)
    serial_number = db.Column(db.String(80), nullable=False, index=True)
    capacity_rating = db.Column(db.String(60), nullable=True)
    installed_on = db.Column(db.Date, nullable=False)
    warranty_expires_on = db.Column(db.Date, nullable=True)
    pm_interval_days = db.Column(db.Integer, nullable=False, default=90)
    last_serviced_on = db.Column(db.Date, nullable=True)
    health_status = db.Column(
        db.Enum(*ASSET_HEALTH_STATUSES, name='facility_asset_health'),
        nullable=False,
        default='OPERATIONAL',
        index=True,
    )
    created_at = db.Column(db.DateTime, default=_utcnow_naive, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'site_id': self.site_id,
            'asset_tag': self.asset_tag,
            'equipment_type': self.equipment_type,
            'manufacturer': self.manufacturer,
            'model_number': self.model_number,
            'serial_number': self.serial_number,
            'capacity_rating': self.capacity_rating,
            'installed_on': self.installed_on.isoformat() if self.installed_on else None,
            'warranty_expires_on': self.warranty_expires_on.isoformat() if self.warranty_expires_on else None,
            'pm_interval_days': self.pm_interval_days,
            'last_serviced_on': self.last_serviced_on.isoformat() if self.last_serviced_on else None,
            'health_status': self.health_status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class CommercialWorkOrder(db.Model):
    __tablename__ = 'commercial_work_orders'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    work_order_number = db.Column(db.String(48), unique=True, nullable=False, index=True)
    account_id = db.Column(db.Integer, db.ForeignKey('b2b_accounts.id', ondelete='CASCADE'), nullable=False, index=True)
    site_id = db.Column(db.Integer, db.ForeignKey('facility_sites.id', ondelete='CASCADE'), nullable=False, index=True)
    asset_id = db.Column(db.Integer, db.ForeignKey('facility_assets.id', ondelete='SET NULL'), nullable=True, index=True)
    work_type = db.Column(db.Enum(*WORK_ORDER_TYPES, name='b2b_wo_types'), nullable=False, index=True)
    priority = db.Column(db.Enum(*WORK_ORDER_PRIORITIES, name='b2b_wo_priorities'), nullable=False, default='MEDIUM')
    scope_summary = db.Column(db.Text, nullable=False)
    status = db.Column(
        db.Enum(*WORK_ORDER_STATUSES, name='b2b_wo_statuses'),
        nullable=False,
        default='OPEN',
        index=True,
    )
    assigned_technician_id = db.Column(
        db.Integer,
        db.ForeignKey('technicians.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    sla_due_at = db.Column(db.DateTime, nullable=False, index=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    sla_breached = db.Column(db.Boolean, nullable=False, default=False, index=True)
    labor_amount = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    parts_amount = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    sla_penalty_credit = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    invoice_id = db.Column(
        db.Integer,
        db.ForeignKey('b2b_consolidated_invoices.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow_naive, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow_naive, onupdate=_utcnow_naive, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'work_order_number': self.work_order_number,
            'account_id': self.account_id,
            'site_id': self.site_id,
            'asset_id': self.asset_id,
            'work_type': self.work_type,
            'priority': self.priority,
            'scope_summary': self.scope_summary,
            'status': self.status,
            'assigned_technician_id': self.assigned_technician_id,
            'sla_due_at': self.sla_due_at.isoformat() if self.sla_due_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'sla_breached': bool(self.sla_breached),
            'labor_amount': float(self.labor_amount or 0),
            'parts_amount': float(self.parts_amount or 0),
            'sla_penalty_credit': float(self.sla_penalty_credit or 0),
            'invoice_id': self.invoice_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class B2BConsolidatedInvoice(db.Model):
    __tablename__ = 'b2b_consolidated_invoices'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    invoice_number = db.Column(db.String(48), unique=True, nullable=False, index=True)
    account_id = db.Column(db.Integer, db.ForeignKey('b2b_accounts.id', ondelete='CASCADE'), nullable=False, index=True)
    billing_period = db.Column(db.String(7), nullable=False, index=True)
    work_order_count = db.Column(db.Integer, nullable=False, default=0)
    gross_subtotal = db.Column(db.Numeric(12, 2), nullable=False)
    sla_credit_total = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    taxable_value = db.Column(db.Numeric(12, 2), nullable=False)
    cgst_amount = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    sgst_amount = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    igst_amount = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    tds_deductible_194c = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    net_payable = db.Column(db.Numeric(12, 2), nullable=False)
    due_date = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(
        db.Enum(*B2B_INVOICE_STATUSES, name='b2b_invoice_statuses'),
        nullable=False,
        default='ISSUED',
        index=True,
    )
    paid_amount = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    created_at = db.Column(db.DateTime, default=_utcnow_naive, nullable=False)

    def to_dict(self) -> dict:
        net = float(self.net_payable or 0)
        paid = float(self.paid_amount or 0)
        return {
            'id': self.id,
            'invoice_number': self.invoice_number,
            'account_id': self.account_id,
            'billing_period': self.billing_period,
            'work_order_count': self.work_order_count,
            'gross_subtotal': float(self.gross_subtotal or 0),
            'sla_credit_total': float(self.sla_credit_total or 0),
            'taxable_value': float(self.taxable_value or 0),
            'cgst_amount': float(self.cgst_amount or 0),
            'sgst_amount': float(self.sgst_amount or 0),
            'igst_amount': float(self.igst_amount or 0),
            'tds_deductible_194c': float(self.tds_deductible_194c or 0),
            'net_payable': net,
            'paid_amount': paid,
            'balance_due': round(max(0.0, net - paid), 2),
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
