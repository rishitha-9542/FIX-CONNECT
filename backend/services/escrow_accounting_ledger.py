"""
FixConnect - Escrow Accounting & Double-Entry Financial Ledger
=============================================================
Strict double-entry financial ledger, multi-tier technician commission settlement,
Indian Goods and Services Tax (GST) calculation (CGST, SGST, IGST), TDS (194-O) withholding,
and dispute escrow reserve lifecycle management.

Zero external banking or payment API dependencies - internal automated ledger engine.
"""

import json
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Any
from flask import has_app_context


class EscrowLedgerEngine:
    """
    Double-entry financial accounting and technician escrow settlement engine.
    """

    # Chart of Accounts (COA) Codes
    ACCOUNT_CODES = {
        'ASSET_BANK_RECEIVABLES': '1010',
        'ASSET_ESCROW_HOLDINGS': '1020',
        'LIABILITY_TECHNICIAN_PAYABLE': '2010',
        'LIABILITY_GST_OUTPUT_CGST': '2021',
        'LIABILITY_GST_OUTPUT_SGST': '2022',
        'LIABILITY_GST_OUTPUT_IGST': '2023',
        'LIABILITY_TDS_WITHHELD_194O': '2030',
        'LIABILITY_CUSTOMER_REFUND_CREDITS': '2040',
        'REVENUE_PLATFORM_COMMISSION': '4010',
        'REVENUE_INSPECTION_FEE_SHARE': '4020',
        'EXPENSE_PAYMENT_GATEWAY_FEES': '5010',
        'EXPENSE_WARRANTY_CONTINGENCY': '5020'
    }

    # Technician Payout Tiers based on Reliability Rating and Completed Jobs
    COMMISSION_TIERS = {
        'BRONZE': {
            'min_jobs': 0,
            'min_rating': 0.0,
            'technician_payout_share': 0.80,  # 80% to technician, 20% platform fee
            'instant_payout_fee_percent': 1.5
        },
        'SILVER': {
            'min_jobs': 25,
            'min_rating': 4.3,
            'technician_payout_share': 0.85,  # 85% to technician, 15% platform fee
            'instant_payout_fee_percent': 1.0
        },
        'GOLD': {
            'min_jobs': 75,
            'min_rating': 4.7,
            'technician_payout_share': 0.90,  # 90% to technician, 10% platform fee
            'instant_payout_fee_percent': 0.5
        },
        'PLATINUM': {
            'min_jobs': 150,
            'min_rating': 4.85,
            'technician_payout_share': 0.94,  # 94% to technician, 6% platform fee
            'instant_payout_fee_percent': 0.0  # Free instant payouts
        }
    }

    # GST Rates in India
    GST_RATE_SERVICES = 0.18  # 18% GST on repair services

    def __init__(self):
        self._journal_entries = []
        self._account_balances = {code: 0.0 for code in self.ACCOUNT_CODES.values()}

    def determine_technician_tier(self, completed_jobs: int, average_rating: float) -> str:
        """Evaluate technician performance metrics to determine commission tier."""
        if completed_jobs >= 150 and average_rating >= 4.85:
            return 'PLATINUM'
        elif completed_jobs >= 75 and average_rating >= 4.70:
            return 'GOLD'
        elif completed_jobs >= 25 and average_rating >= 4.30:
            return 'SILVER'
        return 'BRONZE'

    def calculate_invoice_breakdown(self, gross_labor_amount: float, parts_amount: float,
                                    is_interstate: bool = False,
                                    technician_tier: str = 'BRONZE') -> Dict[str, Any]:
        """
        Compute precise GST tax breakdown, platform commission, TDS withholding,
        and net technician disbursement.
        """
        tier_data = self.COMMISSION_TIERS.get(technician_tier, self.COMMISSION_TIERS['BRONZE'])
        tech_share_rate = tier_data['technician_payout_share']
        platform_rate = 1.0 - tech_share_rate

        # Tax calculation
        # Labor service is subject to 18% GST
        # In intra-state (Andhra Pradesh): 9% CGST + 9% SGST
        # In inter-state: 18% IGST
        gst_taxable_labor = gross_labor_amount
        if is_interstate:
            cgst = 0.0
            sgst = 0.0
            igst = gst_taxable_labor * self.GST_RATE_SERVICES
        else:
            cgst = gst_taxable_labor * (self.GST_RATE_SERVICES / 2.0)
            sgst = gst_taxable_labor * (self.GST_RATE_SERVICES / 2.0)
            igst = 0.0

        total_gst = cgst + sgst + igst
        invoice_total = gross_labor_amount + parts_amount + total_gst

        # Split platform revenue vs technician earnings
        # Parts cost is reimbursed 100% to technician with zero platform deduction
        technician_gross_labor = gross_labor_amount * tech_share_rate
        platform_commission = gross_labor_amount * platform_rate

        # Section 194-O TDS (1.0% tax deducted at source on gross sales for e-commerce participants)
        tds_withheld = gross_labor_amount * 0.01

        # Net payable to technician
        technician_net_payable = technician_gross_labor + parts_amount - tds_withheld

        return {
            "gross_labor_amount": round(gross_labor_amount, 2),
            "parts_amount": round(parts_amount, 2),
            "cgst_amount": round(cgst, 2),
            "sgst_amount": round(sgst, 2),
            "igst_amount": round(igst, 2),
            "total_gst_amount": round(total_gst, 2),
            "invoice_total": round(invoice_total, 2),
            "technician_tier": technician_tier,
            "technician_share_percentage": round(tech_share_rate * 100.0, 1),
            "platform_commission_amount": round(platform_commission, 2),
            "tds_section_194o_withheld": round(tds_withheld, 2),
            "technician_net_payable": round(technician_net_payable, 2)
        }

    def record_journal_entry(self, description: str, debits: List[Tuple[str, float]],
                             credits: List[Tuple[str, float]], reference_id: str) -> Dict[str, Any]:
        """
        Record balanced double-entry transaction.
        Enforces fundamental accounting equation: sum(Debits) == sum(Credits).
        """
        total_debits = sum(round(amt, 2) for _, amt in debits)
        total_credits = sum(round(amt, 2) for _, amt in credits)

        if abs(total_debits - total_credits) > 0.01:
            return {
                "error": f"Out of balance transaction: Total Debits ({total_debits}) != Total Credits ({total_credits})"
            }

        if has_app_context():
            from backend.models.escrow import EscrowLedgerEntry
            existing_count = EscrowLedgerEntry.query.count()
            entry_id = f"JRNL-{existing_count + 1:06d}"
        else:
            entry_id = f"JRNL-{len(self._journal_entries) + 1:06d}"
        timestamp = datetime.utcnow().isoformat()

        # Update ledger balances
        for acct, amt in debits:
            self._account_balances[acct] = self._account_balances.get(acct, 0.0) + amt
        for acct, amt in credits:
            self._account_balances[acct] = self._account_balances.get(acct, 0.0) - amt

        entry_record = {
            "entry_id": entry_id,
            "timestamp": timestamp,
            "reference_id": reference_id,
            "description": description,
            "total_amount": round(total_debits, 2),
            "debits": [{"account_code": a, "amount": round(amt, 2)} for a, amt in debits],
            "credits": [{"account_code": a, "amount": round(amt, 2)} for a, amt in credits]
        }

        self._journal_entries.append(entry_record)
        if has_app_context():
            from backend.extensions import db
            from backend.models.escrow import EscrowLedgerEntry

            row = EscrowLedgerEntry(
                entry_id=entry_id,
                reference_id=reference_id,
                description=description,
                total_amount=entry_record["total_amount"],
                debits_json=json.dumps(entry_record["debits"]),
                credits_json=json.dumps(entry_record["credits"]),
                timestamp=timestamp,
            )
            db.session.add(row)
            db.session.commit()
        return entry_record

    def list_journal_entries(self) -> List[Dict[str, Any]]:
        """Returns double-entry journal entries from DB when in app context."""
        if has_app_context():
            from backend.models.escrow import EscrowLedgerEntry
            rows = EscrowLedgerEntry.query.order_by(EscrowLedgerEntry.created_at.desc()).all()
            return [r.to_dict() for r in rows]
        return list(self._journal_entries)

    def process_booking_payment_into_escrow(self, booking_id: int, invoice_breakdown: Dict[str, Any]) -> Dict[str, Any]:
        """
        Record customer payment settlement into escrow account:
        Debit: 1010 Asset Bank Receivables (Total Invoice)
        Credit: 1020 Asset Escrow Holdings (Held pending customer signoff)
        """
        total = invoice_breakdown["invoice_total"]
        ref_id = f"PAY-BK-{booking_id}"
        return self.record_journal_entry(
            description=f"Customer online payment into escrow for Booking #{booking_id}",
            debits=[(self.ACCOUNT_CODES['ASSET_BANK_RECEIVABLES'], total)],
            credits=[(self.ACCOUNT_CODES['ASSET_ESCROW_HOLDINGS'], total)],
            reference_id=ref_id
        )

    def release_escrow_to_technician(self, booking_id: int, invoice_breakdown: Dict[str, Any]) -> Dict[str, Any]:
        """
        Release escrow funds upon customer approval / OTP completion:
        Debit: 1020 Asset Escrow Holdings
        Credit: 2010 Liability Technician Payable (Net payout)
        Credit: 4010 Revenue Platform Commission
        Credit: 2021/2022 GST Output Tax
        Credit: 2030 TDS Withholding
        """
        escrow_total = invoice_breakdown["invoice_total"]
        tech_net = invoice_breakdown["technician_net_payable"]
        commission = invoice_breakdown["platform_commission_amount"]
        cgst = invoice_breakdown.get("cgst_amount", 0.0)
        sgst = invoice_breakdown.get("sgst_amount", 0.0)
        igst = invoice_breakdown.get("igst_amount", 0.0)
        tds = invoice_breakdown["tds_section_194o_withheld"]

        credits = [
            (self.ACCOUNT_CODES['LIABILITY_TECHNICIAN_PAYABLE'], tech_net),
            (self.ACCOUNT_CODES['REVENUE_PLATFORM_COMMISSION'], commission),
            (self.ACCOUNT_CODES['LIABILITY_TDS_WITHHELD_194O'], tds)
        ]

        if cgst > 0:
            credits.append((self.ACCOUNT_CODES['LIABILITY_GST_OUTPUT_CGST'], cgst))
        if sgst > 0:
            credits.append((self.ACCOUNT_CODES['LIABILITY_GST_OUTPUT_SGST'], sgst))
        if igst > 0:
            credits.append((self.ACCOUNT_CODES['LIABILITY_GST_OUTPUT_IGST'], igst))

        ref_id = f"ESCROW-REL-{booking_id}"
        return self.record_journal_entry(
            description=f"Escrow release and tax recognition for Booking #{booking_id}",
            debits=[(self.ACCOUNT_CODES['ASSET_ESCROW_HOLDINGS'], escrow_total)],
            credits=credits,
            reference_id=ref_id
        )

    def execute_dispute_refund_from_escrow(self, booking_id: int, refund_amount: float) -> Dict[str, Any]:
        """Execute customer refund directly from held escrow on dispute resolution."""
        ref_id = f"DISPUTE-REFUND-{booking_id}"
        return self.record_journal_entry(
            description=f"Dispute escrow refund issued to customer for Booking #{booking_id}",
            debits=[(self.ACCOUNT_CODES['ASSET_ESCROW_HOLDINGS'], refund_amount)],
            credits=[(self.ACCOUNT_CODES['LIABILITY_CUSTOMER_REFUND_CREDITS'], refund_amount)],
            reference_id=ref_id
        )

    def get_trial_balance(self) -> Dict[str, Any]:
        """Generate full trial balance across all general ledger accounts."""
        accounts_summary = []
        total_balance = 0.0

        entries = self.list_journal_entries()
        if has_app_context():
            balances = {code: 0.0 for code in self.ACCOUNT_CODES.values()}
            for entry in entries:
                for d in entry.get("debits", []):
                    balances[d["account_code"]] = balances.get(d["account_code"], 0.0) + float(d["amount"])
                for c in entry.get("credits", []):
                    balances[c["account_code"]] = balances.get(c["account_code"], 0.0) - float(c["amount"])
        else:
            balances = self._account_balances

        for name, code in self.ACCOUNT_CODES.items():
            bal = balances.get(code, 0.0)
            total_balance += bal
            accounts_summary.append({
                "account_name": name,
                "account_code": code,
                "current_balance": round(bal, 2)
            })

        return {
            "accounts": accounts_summary,
            "total_entries_count": len(entries),
            "trial_balance_net_diff": round(total_balance, 4),
            "is_balanced": abs(total_balance) < 0.05
        }


# Global singleton instance
escrow_accounting_ledger = EscrowLedgerEngine()
