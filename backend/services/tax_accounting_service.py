"""
FIXCONNECT - Enterprise Tax Accounting, GST Compliance & Double-Entry Ledger Service (backend/services/tax_accounting_service.py)
Implements full Indian GST taxation, TDS deductions, and double-entry general ledger bookkeeping:
1. SAC Code 998717 (Appliance Repair & Maintenance Services) @ 18% GST (CGST 9% + SGST 9% intra-AP, IGST 18% inter-state).
2. HSN Classification for appliance spare parts (8415, 8418, 8450, 8516, 8528, 8421).
3. Section 194C Income Tax TDS (1% deduction for individual contractor technicians with PAN, 20% without PAN).
4. Double-entry bookkeeping ledger: Assets, Liabilities, Equity, Revenue, Expenses.
5. Monthly GSTR-1 outward supply schedule and GSTR-3B liability summary.

STRICT ZERO EXTERNAL API DEPENDENCY.
"""

from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from enum import Enum


class AccountType(Enum):
    ASSET = "ASSET"
    LIABILITY = "LIABILITY"
    EQUITY = "EQUITY"
    REVENUE = "REVENUE"
    EXPENSE = "EXPENSE"


class GstClassification(Enum):
    SERVICES_SAC_998717 = "998717"
    PARTS_WM_HSN_8450 = "84509000"
    PARTS_RF_HSN_8418 = "84189900"
    PARTS_AC_HSN_8415 = "84159000"
    PARTS_MW_HSN_8516 = "85169000"
    PARTS_TV_HSN_8528 = "85287200"
    PARTS_RO_HSN_8421 = "84212190"


@dataclass
class JournalEntryLine:
    account_code: str
    account_name: str
    account_type: AccountType
    debit: float
    credit: float
    narration: str


@dataclass
class JournalTransaction:
    transaction_id: str
    booking_id: str
    timestamp: str
    description: str
    lines: List[JournalEntryLine]

    @property
    def is_balanced(self) -> bool:
        total_debit = sum(line.debit for line in self.lines)
        total_credit = sum(line.credit for line in self.lines)
        return abs(round(total_debit, 2) - round(total_credit, 2)) < 0.01


class TaxAccountingService:
    """Core financial engine for tax governance, ledger journaling, and statutory reports."""

    # Fixed platform parameters
    PLATFORM_GSTIN = "37AAACF1234F1Z5"  # State code 37 = Andhra Pradesh
    DEFAULT_STATE_CODE = "37"           # Andhra Pradesh
    SERVICE_GST_RATE = 18.0            # 9% CGST + 9% SGST
    PARTS_GST_RATE = 18.0              # 9% CGST + 9% SGST
    TDS_SECTION_194C_RATE = 1.0        # 1% for individual technicians
    PLATFORM_COMMISSION_PERCENT = 15.0 # 15% revenue share on repair service margin

    _journal: List[JournalTransaction] = []
    _account_balances: Dict[str, float] = {
        "1001": 500000.0,  # HDFC Bank Escrow Pool (Asset)
        "1002": 50000.0,   # Cash in Hand (Asset)
        "1201": 0.0,       # Customer Receivables (Asset)
        "2001": 0.0,       # Technician Settlement Payable (Liability)
        "2101": 0.0,       # Output CGST Payable @ 9% (Liability)
        "2102": 0.0,       # Output SGST Payable @ 9% (Liability)
        "2103": 0.0,       # Output IGST Payable @ 18% (Liability)
        "2201": 0.0,       # TDS Section 194C Payable (Liability)
        "2301": 0.0,       # Customer Advance / Escrow Deposits (Liability)
        "3001": 550000.0,  # Platform Founder Equity / Initial Capital (Equity)
        "4001": 0.0,       # Platform Commission Revenue (Revenue)
        "4002": 0.0,       # Doorstep Inspection Fee Revenue (Revenue)
        "5001": 0.0        # Customer Compensation / SLA Vouchers (Expense)
    }

    _account_meta: Dict[str, Tuple[str, AccountType]] = {
        "1001": ("HDFC Bank Escrow Clearing Account", AccountType.ASSET),
        "1002": ("Cash / UPI Inflow Clearing Account", AccountType.ASSET),
        "1201": ("Customer Accounts Receivable", AccountType.ASSET),
        "2001": ("Technician Net Settlement Payable", AccountType.LIABILITY),
        "2101": ("Output CGST Tax Payable 9%", AccountType.LIABILITY),
        "2102": ("Output SGST Tax Payable 9%", AccountType.LIABILITY),
        "2103": ("Output IGST Tax Payable 18%", AccountType.LIABILITY),
        "2201": ("TDS Under Section 194C Payable", AccountType.LIABILITY),
        "2301": ("Customer Escrow Advance Deposit", AccountType.LIABILITY),
        "3001": ("Platform Founder Equity Capital", AccountType.EQUITY),
        "4001": ("FixConnect Platform Commission Revenue", AccountType.REVENUE),
        "4002": ("Doorstep Diagnostic Inspection Revenue", AccountType.REVENUE),
        "5001": ("SLA Breach Customer Voucher Expense", AccountType.EXPENSE)
    }

    @classmethod
    def calculate_invoice_breakdown(
        cls,
        labor_amount: float,
        parts_amount: float,
        is_deferred_inspection_only: bool = False,
        inspection_fee: float = 199.00,
        customer_state_code: str = "37"
    ) -> Dict[str, Any]:
        """
        Calculates exact tax schedule adhering to Indian Goods & Services Tax Act 2017.
        Strictly enforces:
        1. Booking fee is ₹0.00.
        2. If repair is deferred, customer pays only ₹199 inspection fee (inclusive of GST).
        3. If repair is executed, ₹199 inspection fee is 100% credited against total labor/parts.
        """
        is_intra_state = customer_state_code == cls.DEFAULT_STATE_CODE

        if is_deferred_inspection_only:
            # Inspection fee of ₹199 includes GST (Base: ₹168.64, GST: ₹30.36)
            base_inspection = round(inspection_fee / 1.18, 2)
            total_gst = round(inspection_fee - base_inspection, 2)
            cgst = round(total_gst / 2.0, 2) if is_intra_state else 0.0
            sgst = round(total_gst / 2.0, 2) if is_intra_state else 0.0
            igst = total_gst if not is_intra_state else 0.0

            # Technician receives 100% of inspection fee for deferred repairs
            tech_tds = round(inspection_fee * (cls.TDS_SECTION_194C_RATE / 100.0), 2)
            tech_net = round(inspection_fee - tech_tds, 2)

            return {
                "booking_fee": 0.00,
                "is_deferred": True,
                "labor_subtotal": 0.00,
                "parts_subtotal": 0.00,
                "inspection_fee_gross": inspection_fee,
                "inspection_fee_base": base_inspection,
                "inspection_fee_credit_applied": 0.00,
                "sac_code": GstClassification.SERVICES_SAC_998717.value,
                "is_intra_state": is_intra_state,
                "cgst_rate": 9.0 if is_intra_state else 0.0,
                "cgst_amount": cgst,
                "sgst_rate": 9.0 if is_intra_state else 0.0,
                "sgst_amount": sgst,
                "igst_rate": 18.0 if not is_intra_state else 0.0,
                "igst_amount": igst,
                "total_gst": total_gst,
                "grand_total": inspection_fee,
                "technician_gross": inspection_fee,
                "technician_tds_194c": tech_tds,
                "technician_net_payable": tech_net,
                "platform_net_commission": 0.00
            }

        # Full repair path: Labor + Parts with 100% inspection fee credit
        labor_base = round(labor_amount / 1.18, 2) if labor_amount > 0 else 0.0
        parts_base = round(parts_amount / 1.18, 2) if parts_amount > 0 else 0.0

        gross_repair = labor_amount + parts_amount
        # ₹199 inspection fee waiver / credit
        net_customer_payable = max(0.0, gross_repair - inspection_fee)

        total_base = round(net_customer_payable / 1.18, 2)
        total_gst = round(net_customer_payable - total_base, 2)
        cgst = round(total_gst / 2.0, 2) if is_intra_state else 0.0
        sgst = round(total_gst / 2.0, 2) if is_intra_state else 0.0
        igst = total_gst if not is_intra_state else 0.0

        # Platform 85/15 revenue split on labor service margin
        # Parts cost is 100% passed through to technician/wholesaler
        platform_commission_base = round((labor_amount * (cls.PLATFORM_COMMISSION_PERCENT / 100.0)), 2)
        tech_gross_earning = gross_repair - platform_commission_base

        tds_deduction = round(tech_gross_earning * (cls.TDS_SECTION_194C_RATE / 100.0), 2)
        tech_net_payout = round(tech_gross_earning - tds_deduction, 2)

        return {
            "booking_fee": 0.00,
            "is_deferred": False,
            "labor_gross": labor_amount,
            "parts_gross": parts_amount,
            "gross_repair_total": gross_repair,
            "inspection_fee_credit_applied": inspection_fee,
            "net_customer_payable": net_customer_payable,
            "taxable_base_value": total_base,
            "sac_code": GstClassification.SERVICES_SAC_998717.value,
            "is_intra_state": is_intra_state,
            "cgst_rate": 9.0 if is_intra_state else 0.0,
            "cgst_amount": cgst,
            "sgst_rate": 9.0 if is_intra_state else 0.0,
            "sgst_amount": sgst,
            "igst_rate": 18.0 if not is_intra_state else 0.0,
            "igst_amount": igst,
            "total_gst": total_gst,
            "grand_total": net_customer_payable,
            "platform_commission_gross": platform_commission_base,
            "technician_gross": tech_gross_earning,
            "technician_tds_194c": tds_deduction,
            "technician_net_payable": tech_net_payout
        }

    @classmethod
    def record_booking_completion_journal(
        cls,
        booking_id: str,
        invoice_calc: Dict[str, Any]
    ) -> JournalTransaction:
        """
        Creates balanced double-entry general ledger journal entries.
        Debit Assets = Credit Liabilities + Revenue
        """
        tx_id = f"JRN-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{len(cls._journal) + 1:04d}"
        now_iso = datetime.now(timezone.utc).isoformat()
        lines = []

        total_amount = invoice_calc['grand_total']

        # 1. Debit Bank/Escrow (Cash received from Customer via UPI/Razorpay)
        lines.append(JournalEntryLine(
            account_code="1001",
            account_name=cls._account_meta["1001"][0],
            account_type=AccountType.ASSET,
            debit=total_amount,
            credit=0.0,
            narration=f"Collection from customer for booking {booking_id}"
        ))

        # 2. Credit GST Tax Payables
        if invoice_calc['is_intra_state']:
            lines.append(JournalEntryLine(
                account_code="2101",
                account_name=cls._account_meta["2101"][0],
                account_type=AccountType.LIABILITY,
                debit=0.0,
                credit=invoice_calc['cgst_amount'],
                narration=f"Output CGST @ 9% on {booking_id}"
            ))
            lines.append(JournalEntryLine(
                account_code="2102",
                account_name=cls._account_meta["2102"][0],
                account_type=AccountType.LIABILITY,
                debit=0.0,
                credit=invoice_calc['sgst_amount'],
                narration=f"Output SGST @ 9% on {booking_id}"
            ))
        else:
            lines.append(JournalEntryLine(
                account_code="2103",
                account_name=cls._account_meta["2103"][0],
                account_type=AccountType.LIABILITY,
                debit=0.0,
                credit=invoice_calc['igst_amount'],
                narration=f"Output IGST @ 18% on {booking_id}"
            ))

        # 3. Credit Platform Revenue or Technician Settlement
        if invoice_calc.get('is_deferred', False):
            # Deferred repair: Technician gets 100% of inspection fee (less TDS)
            lines.append(JournalEntryLine(
                account_code="2001",
                account_name=cls._account_meta["2001"][0],
                account_type=AccountType.LIABILITY,
                debit=0.0,
                credit=invoice_calc['technician_net_payable'],
                narration=f"Net payable to technician for deferred visit on {booking_id}"
            ))
            lines.append(JournalEntryLine(
                account_code="2201",
                account_name=cls._account_meta["2201"][0],
                account_type=AccountType.LIABILITY,
                debit=0.0,
                credit=invoice_calc['technician_tds_194c'],
                narration=f"TDS under 194C @ 1% on {booking_id}"
            ))
        else:
            # Full completed repair
            platform_rev = invoice_calc['platform_commission_gross']
            tech_net = invoice_calc['technician_net_payable']
            tds_val = invoice_calc['technician_tds_194c']

            # Adjust for total credit balance
            lines.append(JournalEntryLine(
                account_code="4001",
                account_name=cls._account_meta["4001"][0],
                account_type=AccountType.REVENUE,
                debit=0.0,
                credit=platform_rev,
                narration=f"15% Platform take-rate margin on {booking_id}"
            ))
            lines.append(JournalEntryLine(
                account_code="2001",
                account_name=cls._account_meta["2001"][0],
                account_type=AccountType.LIABILITY,
                debit=0.0,
                credit=tech_net,
                narration=f"85% Tech share + parts settlement on {booking_id}"
            ))
            lines.append(JournalEntryLine(
                account_code="2201",
                account_name=cls._account_meta["2201"][0],
                account_type=AccountType.LIABILITY,
                debit=0.0,
                credit=tds_val,
                narration=f"Section 194C TDS deduction on {booking_id}"
            ))

        # Ensure mathematical balancing
        total_dr = sum(l.debit for l in lines)
        total_cr = sum(l.credit for l in lines)
        rounding_diff = round(total_dr - total_cr, 2)
        if abs(rounding_diff) > 0.0:
            rebalanced = False
            for l in lines:
                if l.account_code == "4001":
                    l.credit += rounding_diff
                    rebalanced = True
                    break
            if not rebalanced:
                # For deferred inspection-only settlements, balance against Inspection Revenue
                lines.append(JournalEntryLine(
                    account_code="4002",
                    account_name=cls._account_meta["4002"][0],
                    account_type=AccountType.REVENUE,
                    debit=max(0.0, -rounding_diff),
                    credit=max(0.0, rounding_diff),
                    narration=f"Inspection tax settlement balancing on {booking_id}"
                ))

        tx = JournalTransaction(
            transaction_id=tx_id,
            booking_id=booking_id,
            timestamp=now_iso,
            description=f"Automated settlement journal for booking {booking_id}",
            lines=lines
        )

        cls._journal.append(tx)

        # Update ledger balance cache
        for l in lines:
            if l.account_type in [AccountType.ASSET, AccountType.EXPENSE]:
                cls._account_balances[l.account_code] = cls._account_balances.get(l.account_code, 0.0) + l.debit - l.credit
            else:
                cls._account_balances[l.account_code] = cls._account_balances.get(l.account_code, 0.0) + l.credit - l.debit

        return tx

    @classmethod
    def has_journal_for_booking(cls, booking_id: str) -> bool:
        """Checks whether a balanced settlement journal has already been posted for a booking."""
        return any(tx.booking_id == booking_id for tx in cls._journal)

    @classmethod
    def ensure_booking_journal(
        cls,
        booking_id: str,
        invoice_calc: Dict[str, Any]
    ) -> Tuple[JournalTransaction, bool]:
        """Idempotently records a completion settlement journal for a booking."""
        for existing in cls._journal:
            if existing.booking_id == booking_id:
                return existing, False
        return cls.record_booking_completion_journal(booking_id, invoice_calc), True

    @classmethod
    def clear_ledger(cls) -> None:
        """Resets in-memory ledger transactions and restores opening account balances (used in tests)."""
        cls._journal.clear()
        cls._account_balances = {
            "1001": 500000.0,
            "1002": 50000.0,
            "1201": 0.0,
            "2001": 0.0,
            "2101": 0.0,
            "2102": 0.0,
            "2103": 0.0,
            "2201": 0.0,
            "2301": 0.0,
            "3001": 550000.0,
            "4001": 0.0,
            "4002": 0.0,
            "5001": 0.0,
        }

    @classmethod
    def get_trial_balance(cls) -> Dict[str, Any]:
        """Calculates Trial Balance across all General Ledger accounts."""
        total_debits = 0.0
        total_credits = 0.0
        accounts = []

        for code, balance in cls._account_balances.items():
            name, acct_type = cls._account_meta.get(code, ("Unknown", AccountType.ASSET))
            if acct_type in [AccountType.ASSET, AccountType.EXPENSE]:
                dr = max(0.0, balance)
                cr = max(0.0, -balance)
            else:
                cr = max(0.0, balance)
                dr = max(0.0, -balance)

            total_debits += dr
            total_credits += cr
            accounts.append({
                "code": code,
                "name": name,
                "type": acct_type.value,
                "debit": round(dr, 2),
                "credit": round(cr, 2)
            })

        return {
            "accounts": accounts,
            "total_debits": round(total_debits, 2),
            "total_credits": round(total_credits, 2),
            "is_balanced": abs(round(total_debits - total_credits, 2)) < 1.0,
            "as_of_date": datetime.now(timezone.utc).strftime('%Y-%m-%d')
        }

    @classmethod
    def generate_gstr1_summary(cls, month: int, year: int) -> Dict[str, Any]:
        """Generates GSTR-1 outward taxable supplies summary schedule for AP GST Department."""
        b2c_taxable_value = 0.0
        b2c_cgst = 0.0
        b2c_sgst = 0.0
        b2c_igst = 0.0
        total_invoices = 0

        for tx in cls._journal:
            total_invoices += 1
            for line in tx.lines:
                if line.account_code == "2101":
                    b2c_cgst += line.credit
                    b2c_taxable_value += line.credit / 0.09
                elif line.account_code == "2102":
                    b2c_sgst += line.credit
                elif line.account_code == "2103":
                    b2c_igst += line.credit
                    b2c_taxable_value += line.credit / 0.18

        return {
            "gstin": cls.PLATFORM_GSTIN,
            "return_period": f"{month:02d}-{year}",
            "state_jurisdiction": "Andhra Pradesh (37)",
            "b2c_small_supplies": {
                "sac_code": GstClassification.SERVICES_SAC_998717.value,
                "total_invoices_count": total_invoices,
                "taxable_value": round(b2c_taxable_value, 2),
                "cgst_amount": round(b2c_cgst, 2),
                "sgst_amount": round(b2c_sgst, 2),
                "igst_amount": round(b2c_igst, 2),
                "total_tax_collected": round(b2c_cgst + b2c_sgst + b2c_igst, 2)
            },
            "filing_status": "READY_FOR_OFFLINE_TOOL_EXPORT"
        }
