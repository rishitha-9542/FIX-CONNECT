"""
FIXCONNECT - Section 194C / 206AA / 206AB Technician Tax Withholding ORM Models
Persists verified PAN profiles, cumulative FY payout/TDS totals, individual deduction
ledger entries, and quarterly Form 26Q/16A challan reconciliation status.
"""

from datetime import datetime
from backend.extensions import db


class ContractorTaxProfileRecord(db.Model):
    __tablename__ = 'contractor_tax_profiles'

    technician_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    pan_number = db.Column(db.String(20), nullable=False, default='')
    entity_type = db.Column(db.String(30), nullable=False, default='INDIVIDUAL')
    is_pan_verified = db.Column(db.Boolean, nullable=False, default=False)
    is_itr_filed_last_year = db.Column(db.Boolean, nullable=False, default=True)
    fy_cumulative_payout = db.Column(db.Numeric(14, 2), nullable=False, default=0.00)
    fy_cumulative_tds = db.Column(db.Numeric(14, 2), nullable=False, default=0.00)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'technician_id': self.technician_id,
            'full_name': self.full_name,
            'pan': self.pan_number,
            'entity_type': self.entity_type,
            'is_pan_verified': bool(self.is_pan_verified),
            'is_itr_filed_last_year': bool(self.is_itr_filed_last_year),
            'fy_cumulative_payout': round(float(self.fy_cumulative_payout or 0.0), 2),
            'fy_cumulative_tds': round(float(self.fy_cumulative_tds or 0.0), 2),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class TDSWithholdingRecord(db.Model):
    __tablename__ = 'tds_withholding_entries'

    deduction_id = db.Column(db.String(40), primary_key=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    booking_id = db.Column(db.String(40), nullable=False, index=True)
    gross_amount = db.Column(db.Numeric(12, 2), nullable=False)
    applicable_tds_rate_pct = db.Column(db.Numeric(6, 2), nullable=False)
    tds_amount_deducted = db.Column(db.Numeric(12, 2), nullable=False)
    net_payout_amount = db.Column(db.Numeric(12, 2), nullable=False)
    tds_section = db.Column(db.String(40), nullable=False)
    challan_period_quarter = db.Column(db.String(30), nullable=False, index=True)
    assessment_year = db.Column(db.String(20), nullable=False)
    challan_deposited = db.Column(db.Boolean, nullable=False, default=False)
    challan_bsr_code = db.Column(db.String(20))
    challan_serial_no = db.Column(db.String(40))
    deducted_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'deduction_id': self.deduction_id,
            'technician_id': self.technician_id,
            'booking_id': self.booking_id,
            'gross_amount': round(float(self.gross_amount or 0.0), 2),
            'applicable_tds_rate_pct': round(float(self.applicable_tds_rate_pct or 0.0), 2),
            'tds_amount_deducted': round(float(self.tds_amount_deducted or 0.0), 2),
            'net_payout_amount': round(float(self.net_payout_amount or 0.0), 2),
            'tds_section': self.tds_section,
            'challan_period_quarter': self.challan_period_quarter,
            'assessment_year': self.assessment_year,
            'challan_deposited': bool(self.challan_deposited),
            'challan_bsr_code': self.challan_bsr_code,
            'challan_serial_no': self.challan_serial_no,
            'deducted_at': self.deducted_at.isoformat() if self.deducted_at else None,
        }
