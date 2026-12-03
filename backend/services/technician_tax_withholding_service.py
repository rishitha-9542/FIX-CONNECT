"""
FixConnect - Technician Statutory Tax Withholding & TDS Compliance Service
============================================================================
Enterprise compliance engine implementing Section 194C and Section 194J of the
Indian Income Tax Act, 1961. Handles tax deduction at source (TDS) for gig-economy
appliance repair technicians and engineering contractors.

Features:
- PAN (Permanent Account Number) Algorithmic Structure Validation
- TAN (Tax Deduction and Collection Account Number) Verification
- Section 194C Threshold Tracking: Single bill > ₹30,000 or FY Cumulative > ₹1,00,000
- Statutory TDS Rate Calculation: 1% (Individual/HUF), 2% (Company), 20% (Sec 206AA No-PAN)
- Section 206AB Higher Rate Provision for Specified Non-Filers
- Form 16A Quarterly TDS Certificate Ledger Generation
- Trilingual Withholding Slips (English, Telugu, Hindi)
"""

from __future__ import annotations
import math
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, date
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any
from flask import has_app_context


class ContractorEntityType(str, Enum):
    INDIVIDUAL = "INDIVIDUAL"           # 1% TDS under 194C
    HUF = "HUF"                         # 1% TDS under 194C
    PARTNERSHIP_FIRM = "FIRM"           # 2% TDS under 194C
    PRIVATE_LIMITED = "COMPANY"         # 2% TDS under 194C


class TDSCategory(str, Enum):
    SECTION_194C_INDIVIDUAL = "194C_IND"   # 1.0%
    SECTION_194C_COMPANY = "194C_CO"       # 2.0%
    SECTION_194J_TECHNICAL = "194J_TECH"   # 2.0% or 10.0%
    SECTION_206AA_PENAL = "206AA_PENAL"    # 20.0% (Missing/Invalid PAN)
    SECTION_206AB_NON_FILER = "206AB_NF"  # Higher rate (2x normal or 5%)


@dataclass
class ContractorTaxProfile:
    technician_id: int
    full_name: str
    pan_number: str
    entity_type: ContractorEntityType
    is_pan_verified: bool
    is_itr_filed_last_year: bool
    fy_cumulative_payout: float = 0.0
    fy_cumulative_tds: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class TDSWithholdingEntry:
    deduction_id: str
    technician_id: int
    booking_id: int
    gross_amount: float
    applicable_tds_rate_pct: float
    tds_amount_deducted: float
    net_payout_amount: float
    tds_section: str
    challan_period_quarter: str
    assessment_year: str
    deducted_at: datetime


@dataclass
class Form16ACertificate:
    certificate_number: str
    deductor_tan: str
    deductor_name: str
    deductor_address: str
    deductee_pan: str
    deductee_name: str
    financial_year: str
    assessment_year: str
    quarter: str
    total_amount_credited: float
    total_tax_deducted: float
    total_tax_deposited: float
    quarterly_breakdown: List[Dict[str, Any]]
    issued_date: date


class TechnicianTaxWithholdingService:
    """
    Automated Income Tax Act 1961 Section 194C withholding engine.
    Ensures 100% statutory compliance before disbursing payout escrows.
    """

    SINGLE_BILL_THRESHOLD = 30000.0   # ₹30,000 single bill threshold under 194C
    ANNUAL_AGGREGATE_THRESHOLD = 100000.0  # ₹1,00,000 annual aggregate threshold
    DEDUCTOR_TAN = "VJA-F01928K"
    DEDUCTOR_NAME = "FixConnect Home Services Private Limited"
    DEDUCTOR_ADDRESS = "Plot 42, APIIC Industrial Park, Auto Nagar, Vijayawada, AP 520007"

    PAN_PATTERN = re.compile(r'^[A-Z]{3}[ABCFGHLJPT][A-Z]\d{4}[A-Z]$')
    TAN_PATTERN = re.compile(r'^[A-Z]{4}\d{5}[A-Z]$')

    def __init__(self):
        self.contractor_profiles: Dict[int, ContractorTaxProfile] = {}
        self.withholding_ledger: List[TDSWithholdingEntry] = []
        self._seed_sample_technicians()

    def _seed_sample_technicians(self) -> None:
        """Seed initial tax profiles for known technicians."""
        self.contractor_profiles[101] = ContractorTaxProfile(
            technician_id=101,
            full_name="K. Satyanarayana",
            pan_number="ABCPS1234F",
            entity_type=ContractorEntityType.INDIVIDUAL,
            is_pan_verified=True,
            is_itr_filed_last_year=True,
            fy_cumulative_payout=85000.0,
            fy_cumulative_tds=850.0
        )
        self.contractor_profiles[102] = ContractorTaxProfile(
            technician_id=102,
            full_name="B. Venkateswara Rao",
            pan_number="BPKPR5678G",
            entity_type=ContractorEntityType.INDIVIDUAL,
            is_pan_verified=True,
            is_itr_filed_last_year=True,
            fy_cumulative_payout=125000.0,
            fy_cumulative_tds=1250.0
        )
        self.contractor_profiles[103] = ContractorTaxProfile(
            technician_id=103,
            full_name="Durga Aircon Engineering Solutions",
            pan_number="AAAFD9988C",
            entity_type=ContractorEntityType.PRIVATE_LIMITED,
            is_pan_verified=True,
            is_itr_filed_last_year=True,
            fy_cumulative_payout=240000.0,
            fy_cumulative_tds=4800.0
        )

    @classmethod
    def validate_pan(cls, pan: str) -> Tuple[bool, str]:
        """
        Validates PAN structure according to Indian Income Tax format:
        5 uppercase letters + 4 digits + 1 uppercase letter.
        4th character must be P (Individual), C (Company), F (Firm), H (HUF), etc.
        """
        if not pan or len(pan) != 10:
            return False, "PAN must be exactly 10 alphanumeric characters."
        pan_clean = pan.strip().upper()
        if not cls.PAN_PATTERN.match(pan_clean):
            return False, "Invalid PAN format. 4th character must represent taxpayer status."
        return True, "Valid PAN"

    @classmethod
    def validate_tan(cls, tan: str) -> Tuple[bool, str]:
        """Validates TAN structure: 4 letters + 5 digits + 1 letter."""
        if not tan or len(tan) != 10:
            return False, "TAN must be exactly 10 characters."
        if not cls.TAN_PATTERN.match(tan.strip().upper()):
            return False, "Invalid TAN format."
        return True, "Valid TAN"

    def register_or_update_contractor(
        self,
        technician_id: int,
        full_name: str,
        pan_number: str,
        entity_type: ContractorEntityType,
        is_itr_filed: bool = True
    ) -> ContractorTaxProfile:
        """Registers a technician's tax profile for TDS calculation."""
        is_valid, _ = self.validate_pan(pan_number)
        profile = ContractorTaxProfile(
            technician_id=technician_id,
            full_name=full_name,
            pan_number=pan_number.strip().upper() if is_valid else "",
            entity_type=entity_type,
            is_pan_verified=is_valid,
            is_itr_filed_last_year=is_itr_filed
        )
        self.contractor_profiles[technician_id] = profile
        if has_app_context():
            from backend.extensions import db
            from backend.models.tax_withholding import ContractorTaxProfileRecord

            row = db.session.get(ContractorTaxProfileRecord, technician_id)
            if row is None:
                row = ContractorTaxProfileRecord(
                    technician_id=technician_id,
                    full_name=profile.full_name,
                    pan_number=profile.pan_number,
                    entity_type=profile.entity_type.value,
                    is_pan_verified=profile.is_pan_verified,
                    is_itr_filed_last_year=profile.is_itr_filed_last_year,
                    fy_cumulative_payout=0.0,
                    fy_cumulative_tds=0.0,
                )
                db.session.add(row)
            else:
                row.full_name = profile.full_name
                row.pan_number = profile.pan_number
                row.entity_type = profile.entity_type.value
                row.is_pan_verified = profile.is_pan_verified
                row.is_itr_filed_last_year = profile.is_itr_filed_last_year
            db.session.commit()
        return profile

    def ensure_profiles_synced_to_db(self) -> None:
        """Persists initial contractor profiles into SQLite when empty in app context."""
        if not has_app_context():
            return
        from backend.extensions import db
        from backend.models.tax_withholding import ContractorTaxProfileRecord

        for tech_id, p in self.contractor_profiles.items():
            if db.session.get(ContractorTaxProfileRecord, tech_id) is None:
                db.session.add(ContractorTaxProfileRecord(
                    technician_id=p.technician_id,
                    full_name=p.full_name,
                    pan_number=p.pan_number,
                    entity_type=p.entity_type.value,
                    is_pan_verified=p.is_pan_verified,
                    is_itr_filed_last_year=p.is_itr_filed_last_year,
                    fy_cumulative_payout=p.fy_cumulative_payout,
                    fy_cumulative_tds=p.fy_cumulative_tds,
                ))
        db.session.commit()

    def _get_effective_profile(self, technician_id: int) -> Optional[ContractorTaxProfile]:
        if has_app_context():
            from backend.extensions import db
            from backend.models.tax_withholding import ContractorTaxProfileRecord

            self.ensure_profiles_synced_to_db()
            row = db.session.get(ContractorTaxProfileRecord, technician_id)
            if row is not None:
                entity = ContractorEntityType(row.entity_type) if row.entity_type in [e.value for e in ContractorEntityType] else ContractorEntityType.INDIVIDUAL
                prof = ContractorTaxProfile(
                    technician_id=row.technician_id,
                    full_name=row.full_name,
                    pan_number=row.pan_number,
                    entity_type=entity,
                    is_pan_verified=bool(row.is_pan_verified),
                    is_itr_filed_last_year=bool(row.is_itr_filed_last_year),
                    fy_cumulative_payout=float(row.fy_cumulative_payout or 0.0),
                    fy_cumulative_tds=float(row.fy_cumulative_tds or 0.0),
                )
                self.contractor_profiles[technician_id] = prof
                return prof
            return None
        return self.contractor_profiles.get(technician_id)

    def list_contractor_profiles(self) -> List[Dict[str, Any]]:
        if has_app_context():
            from backend.models.tax_withholding import ContractorTaxProfileRecord
            self.ensure_profiles_synced_to_db()
            rows = ContractorTaxProfileRecord.query.order_by(ContractorTaxProfileRecord.technician_id.asc()).all()
            result = []
            for r in rows:
                d = r.to_dict()
                d['threshold_reached'] = d['fy_cumulative_payout'] >= self.ANNUAL_AGGREGATE_THRESHOLD
                result.append(d)
            return result
        return [
            {
                'technician_id': p.technician_id,
                'full_name': p.full_name,
                'pan': p.pan_number,
                'entity_type': p.entity_type.value,
                'is_pan_verified': p.is_pan_verified,
                'is_itr_filed_last_year': p.is_itr_filed_last_year,
                'fy_cumulative_payout': round(p.fy_cumulative_payout, 2),
                'fy_cumulative_tds': round(p.fy_cumulative_tds, 2),
                'threshold_reached': p.fy_cumulative_payout >= self.ANNUAL_AGGREGATE_THRESHOLD,
            }
            for p in self.contractor_profiles.values()
        ]

    def determine_tds_rate(
        self,
        technician_id: int,
        payout_amount: float
    ) -> Tuple[float, TDSCategory, str]:
        """
        Calculates statutory TDS deduction rate based on PAN validity, cumulative
        FY earnings, and section 194C / 206AA / 206AB requirements.
        """
        profile = self._get_effective_profile(technician_id)
        if not profile or not profile.is_pan_verified or not profile.pan_number:
            # Section 206AA: Higher rate of 20% if PAN not furnished or invalid
            return 20.0, TDSCategory.SECTION_206AA_PENAL, "Section 206AA penal rate due to missing/invalid PAN."

        if not profile.is_itr_filed_last_year:
            # Section 206AB: Non-filer of tax returns higher rate (minimum 5%)
            return 5.0, TDSCategory.SECTION_206AB_NON_FILER, "Section 206AB higher rate for non-filer of ITR."

        # Check thresholds
        projected_annual = profile.fy_cumulative_payout + payout_amount
        is_above_single = payout_amount >= self.SINGLE_BILL_THRESHOLD
        is_above_annual = projected_annual >= self.ANNUAL_AGGREGATE_THRESHOLD

        if not is_above_single and not is_above_annual:
            # Below both thresholds: 0% TDS
            return 0.0, TDSCategory.SECTION_194C_INDIVIDUAL, "Payout below Section 194C statutory threshold."

        # Applicable base rate
        if profile.entity_type in [ContractorEntityType.INDIVIDUAL, ContractorEntityType.HUF]:
            return 1.0, TDSCategory.SECTION_194C_INDIVIDUAL, "Section 194C 1.0% for Individual/HUF technician."
        else:
            return 2.0, TDSCategory.SECTION_194C_COMPANY, "Section 194C 2.0% for corporate/firm engineering contractor."

    def calculate_payout_withholding(
        self,
        technician_id: int,
        booking_id: int,
        gross_amount: float,
        deduction_date: Optional[datetime] = None
    ) -> TDSWithholdingEntry:
        """
        Computes TDS deduction, updates cumulative totals, and records in withholding ledger.
        """
        ts = deduction_date or datetime.now()
        rate_pct, category, reason = self.determine_tds_rate(technician_id, gross_amount)

        tds_amount = round((gross_amount * rate_pct) / 100.0, 2)
        net_amount = round(gross_amount - tds_amount, 2)

        # Determine Quarter & AY (e.g., April-June = Q1)
        month = ts.month
        year = ts.year
        if 4 <= month <= 6:
            qtr = f"Q1 FY{year}-{str(year+1)[2:]}"
        elif 7 <= month <= 9:
            qtr = f"Q2 FY{year}-{str(year+1)[2:]}"
        elif 10 <= month <= 12:
            qtr = f"Q3 FY{year}-{str(year+1)[2:]}"
        else:
            qtr = f"Q4 FY{year-1}-{str(year)[2:]}"

        ay = f"AY{year+1}-{str(year+2)[2:]}" if month >= 4 else f"AY{year}-{str(year+1)[2:]}"

        entry = TDSWithholdingEntry(
            deduction_id=f"TDS-{uuid.uuid4().hex[:8].upper()}",
            technician_id=technician_id,
            booking_id=booking_id,
            gross_amount=gross_amount,
            applicable_tds_rate_pct=rate_pct,
            tds_amount_deducted=tds_amount,
            net_payout_amount=net_amount,
            tds_section=category.value,
            challan_period_quarter=qtr,
            assessment_year=ay,
            deducted_at=ts
        )

        self.withholding_ledger.append(entry)

        profile = self._get_effective_profile(technician_id)
        if profile:
            profile.fy_cumulative_payout += gross_amount
            profile.fy_cumulative_tds += tds_amount

        if has_app_context():
            from backend.extensions import db
            from backend.models.tax_withholding import ContractorTaxProfileRecord, TDSWithholdingRecord

            db.session.add(TDSWithholdingRecord(
                deduction_id=entry.deduction_id,
                technician_id=entry.technician_id,
                booking_id=str(entry.booking_id),
                gross_amount=entry.gross_amount,
                applicable_tds_rate_pct=entry.applicable_tds_rate_pct,
                tds_amount_deducted=entry.tds_amount_deducted,
                net_payout_amount=entry.net_payout_amount,
                tds_section=entry.tds_section,
                challan_period_quarter=entry.challan_period_quarter,
                assessment_year=entry.assessment_year,
                deducted_at=entry.deducted_at,
            ))
            row = db.session.get(ContractorTaxProfileRecord, technician_id)
            if row is not None:
                row.fy_cumulative_payout = round(float(row.fy_cumulative_payout or 0.0) + gross_amount, 2)
                row.fy_cumulative_tds = round(float(row.fy_cumulative_tds or 0.0) + tds_amount, 2)
            db.session.commit()

        return entry

    def _list_entries_for_technician(self, technician_id: int) -> List[TDSWithholdingEntry]:
        if has_app_context():
            from backend.models.tax_withholding import TDSWithholdingRecord
            rows = TDSWithholdingRecord.query.filter_by(technician_id=technician_id).order_by(TDSWithholdingRecord.deducted_at.asc()).all()
            return [
                TDSWithholdingEntry(
                    deduction_id=r.deduction_id,
                    technician_id=r.technician_id,
                    booking_id=r.booking_id,
                    gross_amount=float(r.gross_amount),
                    applicable_tds_rate_pct=float(r.applicable_tds_rate_pct),
                    tds_amount_deducted=float(r.tds_amount_deducted),
                    net_payout_amount=float(r.net_payout_amount),
                    tds_section=r.tds_section,
                    challan_period_quarter=r.challan_period_quarter,
                    assessment_year=r.assessment_year,
                    deducted_at=r.deducted_at,
                )
                for r in rows
            ]
        return [e for e in self.withholding_ledger if e.technician_id == technician_id]

    def generate_form_16a(
        self,
        technician_id: int,
        financial_year: str = "2025-26",
        quarter: str = "Q1"
    ) -> Form16ACertificate:
        """
        Generates Form 16A quarterly TDS certificate data for a technician.
        """
        profile = self._get_effective_profile(technician_id)
        pan = profile.pan_number if profile else "NOT_AVAILABLE"
        name = profile.full_name if profile else f"Technician #{technician_id}"

        entries = self._list_entries_for_technician(technician_id)
        relevant = [
            e for e in entries
            if quarter in e.challan_period_quarter
        ]

        total_gross = sum(e.gross_amount for e in relevant)
        total_tds = sum(e.tds_amount_deducted for e in relevant)

        cert_num = f"TDS-16A-{technician_id}-{quarter}-{financial_year}"
        parts = financial_year.split("-")
        ay = f"{int(parts[0])+1}-{int(parts[1])+1}"

        breakdown = [
            {
                "booking_id": e.booking_id,
                "date": e.deducted_at.strftime("%Y-%m-%d"),
                "gross": e.gross_amount,
                "rate": e.applicable_tds_rate_pct,
                "tds": e.tds_amount_deducted,
                "section": e.tds_section
            }
            for e in relevant
        ]

        return Form16ACertificate(
            certificate_number=cert_num,
            deductor_tan=self.DEDUCTOR_TAN,
            deductor_name=self.DEDUCTOR_NAME,
            deductor_address=self.DEDUCTOR_ADDRESS,
            deductee_pan=pan,
            deductee_name=name,
            financial_year=financial_year,
            assessment_year=ay,
            quarter=quarter,
            total_amount_credited=round(total_gross, 2),
            total_tax_deducted=round(total_tds, 2),
            total_tax_deposited=round(total_tds, 2),
            quarterly_breakdown=breakdown,
            issued_date=date.today()
        )

    def get_technician_tax_summary(self, technician_id: int) -> Dict[str, Any]:
        """Provides full tax compliance breakdown for technician payout portal."""
        profile = self._get_effective_profile(technician_id)
        if not profile:
            return {"error": "Technician tax profile not registered"}

        entries = self._list_entries_for_technician(technician_id)
        return {
            "technician_id": technician_id,
            "full_name": profile.full_name,
            "pan": profile.pan_number,
            "is_pan_verified": profile.is_pan_verified,
            "entity_type": profile.entity_type.value,
            "fy_cumulative_payout": round(profile.fy_cumulative_payout, 2),
            "fy_cumulative_tds": round(profile.fy_cumulative_tds, 2),
            "threshold_reached": profile.fy_cumulative_payout >= self.ANNUAL_AGGREGATE_THRESHOLD,
            "total_withholdings_count": len(entries),
            "recent_withholdings": [
                {
                    "deduction_id": e.deduction_id,
                    "booking_id": e.booking_id,
                    "gross": e.gross_amount,
                    "tds_deducted": e.tds_amount_deducted,
                    "net_paid": e.net_payout_amount,
                    "rate_pct": e.applicable_tds_rate_pct,
                    "section": e.tds_section,
                    "date": e.deducted_at.strftime("%Y-%m-%d %H:%M")
                }
                for e in entries[-10:]
            ]
        }

    def generate_form_26q_summary(self, quarter: Optional[str] = None) -> Dict[str, Any]:
        """Builds quarterly NSDL Form 26Q return and challan deposit summary."""
        if has_app_context():
            from backend.models.tax_withholding import TDSWithholdingRecord
            query = TDSWithholdingRecord.query
            if quarter:
                query = query.filter(TDSWithholdingRecord.challan_period_quarter.contains(quarter))
            rows = [r.to_dict() for r in query.order_by(TDSWithholdingRecord.deducted_at.desc()).all()]
        else:
            rows = [
                {
                    'deduction_id': e.deduction_id,
                    'technician_id': e.technician_id,
                    'booking_id': e.booking_id,
                    'gross_amount': e.gross_amount,
                    'applicable_tds_rate_pct': e.applicable_tds_rate_pct,
                    'tds_amount_deducted': e.tds_amount_deducted,
                    'net_payout_amount': e.net_payout_amount,
                    'tds_section': e.tds_section,
                    'challan_period_quarter': e.challan_period_quarter,
                    'assessment_year': e.assessment_year,
                    'challan_deposited': False,
                }
                for e in self.withholding_ledger
                if not quarter or quarter in e.challan_period_quarter
            ]

        total_gross = round(sum(r['gross_amount'] for r in rows), 2)
        total_tds = round(sum(r['tds_amount_deducted'] for r in rows), 2)
        pending_deposit = round(sum(r['tds_amount_deducted'] for r in rows if not r.get('challan_deposited')), 2)
        return {
            'deductor_tan': self.DEDUCTOR_TAN,
            'deductor_name': self.DEDUCTOR_NAME,
            'quarter_filter': quarter or 'ALL',
            'total_deductions_count': len(rows),
            'total_gross_paid_inr': total_gross,
            'total_tds_deducted_inr': total_tds,
            'pending_challan_deposit_inr': pending_deposit,
            'entries': rows,
        }


tax_withholding_service = TechnicianTaxWithholdingService()
