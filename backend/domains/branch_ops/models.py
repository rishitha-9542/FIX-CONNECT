"""
FIXCONNECT - Branch Operations ORM Models
Defines ServiceBranch, BranchStaffAssignment, BranchCapacityWindow,
BranchRoyaltySettlement, and BranchEscalationTransfer.
"""

import json
from datetime import datetime, date
from backend.extensions import db


class ServiceBranch(db.Model):
    """Represents a company-owned hub, franchise center, or express kiosk."""

    __tablename__ = 'service_branches'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    branch_code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    branch_type = db.Column(
        db.Enum('COMPANY_HUB', 'FRANCHISE', 'EXPRESS_KIOSK', name='branch_types'),
        nullable=False,
        default='FRANCHISE',
        index=True,
    )
    city = db.Column(db.String(100), nullable=False, index=True)
    state_code = db.Column(db.String(4), nullable=False, index=True)
    pincode = db.Column(db.String(6), nullable=False, index=True)
    latitude = db.Column(db.Numeric(10, 7), nullable=False)
    longitude = db.Column(db.Numeric(10, 7), nullable=False)
    gstin = db.Column(db.String(15), nullable=False)
    service_radius_km = db.Column(db.Numeric(6, 2), nullable=False, default=15.00)
    daily_bay_capacity = db.Column(db.Integer, nullable=False, default=8)
    operating_hours_json = db.Column(
        db.Text,
        nullable=False,
        default='{"mon_sat":"08:30-20:30","sun":"10:00-17:00"}',
    )
    manager_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    status = db.Column(
        db.Enum('ONBOARDING', 'ACTIVE', 'SUSPENDED', 'CLOSED', name='branch_statuses'),
        nullable=False,
        default='ONBOARDING',
        index=True,
    )
    royalty_rate_pct = db.Column(db.Numeric(5, 2), nullable=False, default=12.00)
    marketing_fund_pct = db.Column(db.Numeric(5, 2), nullable=False, default=2.00)
    tds_rate_pct = db.Column(db.Numeric(5, 2), nullable=False, default=5.00)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    staff_assignments = db.relationship(
        'BranchStaffAssignment',
        backref='branch',
        lazy='dynamic',
        cascade='all, delete-orphan',
    )
    capacity_windows = db.relationship(
        'BranchCapacityWindow',
        backref='branch',
        lazy='dynamic',
        cascade='all, delete-orphan',
    )
    royalty_settlements = db.relationship(
        'BranchRoyaltySettlement',
        backref='branch',
        lazy='dynamic',
        cascade='all, delete-orphan',
    )

    def parsed_operating_hours(self) -> dict:
        """Parses operating_hours_json safely into a dictionary."""
        try:
            parsed = json.loads(self.operating_hours_json or '{}')
            return parsed if isinstance(parsed, dict) else {}
        except (TypeError, ValueError):
            return {}

    def to_dict(self, public_view: bool = False) -> dict:
        """Serializes the ServiceBranch model to a JSON-safe dictionary."""
        base = {
            'id': self.id,
            'branch_code': self.branch_code,
            'name': self.name,
            'branch_type': self.branch_type,
            'city': self.city,
            'state_code': self.state_code,
            'pincode': self.pincode,
            'latitude': float(self.latitude) if self.latitude is not None else 0.0,
            'longitude': float(self.longitude) if self.longitude is not None else 0.0,
            'service_radius_km': float(self.service_radius_km) if self.service_radius_km is not None else 15.0,
            'daily_bay_capacity': self.daily_bay_capacity,
            'operating_hours': self.parsed_operating_hours(),
            'status': self.status,
        }
        if not public_view:
            base.update({
                'gstin': self.gstin,
                'operating_hours_json': self.operating_hours_json,
                'manager_user_id': self.manager_user_id,
                'royalty_rate_pct': float(self.royalty_rate_pct) if self.royalty_rate_pct is not None else 12.0,
                'marketing_fund_pct': float(self.marketing_fund_pct) if self.marketing_fund_pct is not None else 2.0,
                'tds_rate_pct': float(self.tds_rate_pct) if self.tds_rate_pct is not None else 5.0,
                'created_at': self.created_at.isoformat() if self.created_at else None,
                'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            })
        return base


class BranchStaffAssignment(db.Model):
    """Maps technicians to service branches with allocation percentage and shift window."""

    __tablename__ = 'branch_staff_assignments'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    branch_id = db.Column(
        db.Integer,
        db.ForeignKey('service_branches.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    technician_id = db.Column(
        db.Integer,
        db.ForeignKey('technicians.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    role_title = db.Column(
        db.Enum('LEAD_TECH', 'SENIOR_TECH', 'FIELD_TECH', name='branch_staff_roles'),
        nullable=False,
        default='FIELD_TECH',
    )
    allocation_pct = db.Column(db.Integer, nullable=False, default=100)
    shift_window = db.Column(
        db.Enum('MORNING', 'AFTERNOON', 'FULL_DAY', name='branch_shift_windows'),
        nullable=False,
        default='FULL_DAY',
    )
    is_primary = db.Column(db.Boolean, nullable=False, default=True)
    status = db.Column(
        db.Enum('ACTIVE', 'RELIEVED', name='branch_staff_statuses'),
        nullable=False,
        default='ACTIVE',
        index=True,
    )
    effective_from = db.Column(db.Date, nullable=False, default=date.today)
    effective_to = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self) -> dict:
        """Serializes staff assignment details."""
        return {
            'id': self.id,
            'branch_id': self.branch_id,
            'technician_id': self.technician_id,
            'role_title': self.role_title,
            'allocation_pct': self.allocation_pct,
            'shift_window': self.shift_window,
            'is_primary': self.is_primary,
            'status': self.status,
            'effective_from': self.effective_from.isoformat() if self.effective_from else None,
            'effective_to': self.effective_to.isoformat() if self.effective_to else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class BranchCapacityWindow(db.Model):
    """Tracks daily bay capacity, reservations, and blocks per branch shift slot."""

    __tablename__ = 'branch_capacity_windows'
    __table_args__ = (
        db.UniqueConstraint('branch_id', 'window_date', 'slot_name', name='uq_branch_window_slot'),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    branch_id = db.Column(
        db.Integer,
        db.ForeignKey('service_branches.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    window_date = db.Column(db.String(10), nullable=False, index=True)
    slot_name = db.Column(
        db.Enum('MORNING', 'AFTERNOON', 'EVENING', name='branch_capacity_slots'),
        nullable=False,
    )
    total_bays = db.Column(db.Integer, nullable=False, default=4)
    reserved_bays = db.Column(db.Integer, nullable=False, default=0)
    blocked_bays = db.Column(db.Integer, nullable=False, default=0)
    hold_reason = db.Column(db.String(255), nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    @property
    def available_bays(self) -> int:
        return max(0, int(self.total_bays or 0) - int(self.reserved_bays or 0) - int(self.blocked_bays or 0))

    def to_dict(self) -> dict:
        """Serializes capacity window and derived availability metrics."""
        total = int(self.total_bays or 0)
        reserved = int(self.reserved_bays or 0)
        blocked = int(self.blocked_bays or 0)
        available = max(0, total - reserved - blocked)
        utilization = round((reserved / total) * 100.0, 2) if total > 0 else 0.0
        return {
            'id': self.id,
            'branch_id': self.branch_id,
            'window_date': self.window_date,
            'slot_name': self.slot_name,
            'total_bays': total,
            'reserved_bays': reserved,
            'blocked_bays': blocked,
            'available_bays': available,
            'utilization_pct': utilization,
            'hold_reason': self.hold_reason,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class BranchRoyaltySettlement(db.Model):
    """Records monthly franchise royalty, marketing fund, GST, and TDS settlements."""

    __tablename__ = 'branch_royalty_settlements'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    settlement_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    branch_id = db.Column(
        db.Integer,
        db.ForeignKey('service_branches.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    period_month = db.Column(db.String(7), nullable=False, index=True)
    gross_revenue = db.Column(db.Numeric(12, 2), nullable=False)
    parts_passthrough = db.Column(db.Numeric(12, 2), nullable=False, default=0.00)
    commissionable_revenue = db.Column(db.Numeric(12, 2), nullable=False)
    royalty_fee = db.Column(db.Numeric(12, 2), nullable=False)
    marketing_fee = db.Column(db.Numeric(12, 2), nullable=False)
    gst_on_fees = db.Column(db.Numeric(12, 2), nullable=False)
    tds_withheld = db.Column(db.Numeric(12, 2), nullable=False)
    net_franchise_remittance = db.Column(db.Numeric(12, 2), nullable=False)
    status = db.Column(
        db.Enum('DRAFT', 'APPROVED', 'SETTLED', 'DISPUTED', name='royalty_settlement_statuses'),
        nullable=False,
        default='DRAFT',
        index=True,
    )
    utr_reference = db.Column(db.String(64), nullable=True)
    settled_at = db.Column(db.DateTime, nullable=True)
    created_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self) -> dict:
        """Serializes royalty settlement ledger entry."""
        return {
            'id': self.id,
            'settlement_code': self.settlement_code,
            'branch_id': self.branch_id,
            'branch_code': self.branch.branch_code if self.branch else None,
            'branch_name': self.branch.name if self.branch else None,
            'period_month': self.period_month,
            'gross_revenue': float(self.gross_revenue or 0),
            'parts_passthrough': float(self.parts_passthrough or 0),
            'commissionable_revenue': float(self.commissionable_revenue or 0),
            'royalty_fee': float(self.royalty_fee or 0),
            'marketing_fee': float(self.marketing_fee or 0),
            'gst_on_fees': float(self.gst_on_fees or 0),
            'tds_withheld': float(self.tds_withheld or 0),
            'net_franchise_remittance': float(self.net_franchise_remittance or 0),
            'status': self.status,
            'utr_reference': self.utr_reference,
            'settled_at': self.settled_at.isoformat() if self.settled_at else None,
            'created_by_user_id': self.created_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class BranchEscalationTransfer(db.Model):
    """Tracks inter-branch booking escalation transfers when a branch hits overload or skill gap."""

    __tablename__ = 'branch_escalation_transfers'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    booking_id = db.Column(db.String(40), nullable=False, index=True)
    from_branch_id = db.Column(
        db.Integer,
        db.ForeignKey('service_branches.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    to_branch_id = db.Column(
        db.Integer,
        db.ForeignKey('service_branches.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    reason = db.Column(db.Text, nullable=False)
    priority = db.Column(
        db.Enum('NORMAL', 'HIGH', 'CRITICAL', name='escalation_priorities'),
        nullable=False,
        default='NORMAL',
    )
    status = db.Column(
        db.Enum('REQUESTED', 'ACCEPTED', 'REJECTED', 'COMPLETED', name='escalation_statuses'),
        nullable=False,
        default='REQUESTED',
        index=True,
    )
    decided_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self) -> dict:
        """Serializes inter-branch escalation transfer record."""
        return {
            'id': self.id,
            'booking_id': self.booking_id,
            'from_branch_id': self.from_branch_id,
            'to_branch_id': self.to_branch_id,
            'reason': self.reason,
            'priority': self.priority,
            'status': self.status,
            'decided_by_user_id': self.decided_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
