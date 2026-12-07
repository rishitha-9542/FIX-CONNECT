"""
FIXCONNECT - Spare Returns ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class SpareReturnAuthorization(db.Model):
    __tablename__ = 'spr_return_authorizations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    rma_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    sku_code = db.Column(db.String(40), nullable=False, index=True)
    qty_returned = db.Column(db.Integer, nullable=False)
    original_unit_cost_inr = db.Column(db.Float, nullable=False)
    return_reason = db.Column(db.String(32), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='REQUESTED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'rma_ref': self.rma_ref,
            'technician_id': self.technician_id,
            'sku_code': self.sku_code,
            'qty_returned': self.qty_returned,
            'original_unit_cost_inr': round(float(self.original_unit_cost_inr), 2),
            'return_reason': self.return_reason,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ReturnHubInspection(db.Model):
    __tablename__ = 'spr_hub_inspections'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    inspect_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    rma_id = db.Column(
        db.Integer,
        db.ForeignKey('spr_return_authorizations.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    condition_grade = db.Column(db.String(24), nullable=False)
    restock_fee_pct = db.Column(db.Float, nullable=False)
    inspector_id = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'inspect_ref': self.inspect_ref,
            'rma_id': self.rma_id,
            'condition_grade': self.condition_grade,
            'restock_fee_pct': round(float(self.restock_fee_pct), 2),
            'inspector_id': self.inspector_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class TechnicianCreditMemo(db.Model):
    __tablename__ = 'spr_credit_memos'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    memo_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    rma_id = db.Column(
        db.Integer,
        db.ForeignKey('spr_return_authorizations.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    gross_value_inr = db.Column(db.Float, nullable=False)
    restocking_fee_inr = db.Column(db.Float, nullable=False)
    net_credit_inr = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'memo_ref': self.memo_ref,
            'rma_id': self.rma_id,
            'technician_id': self.technician_id,
            'gross_value_inr': round(float(self.gross_value_inr), 2),
            'restocking_fee_inr': round(float(self.restocking_fee_inr), 2),
            'net_credit_inr': round(float(self.net_credit_inr), 2),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class DefectiveVendorClaim(db.Model):
    __tablename__ = 'spr_defective_batch_flags'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    claim_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    sku_code = db.Column(db.String(40), nullable=False, index=True)
    vendor_name = db.Column(db.String(100), nullable=False)
    qty_defective = db.Column(db.Integer, nullable=False)
    claim_status = db.Column(db.String(24), nullable=False, default='OPEN', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'claim_ref': self.claim_ref,
            'sku_code': self.sku_code,
            'vendor_name': self.vendor_name,
            'qty_defective': self.qty_defective,
            'claim_status': self.claim_status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
