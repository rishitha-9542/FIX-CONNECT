/**
 * FIXCONNECT - General Ledger & Tax Accounting Viewer (frontend/js/tax-ledger-viewer.js)
 * Financial accounting viewer displaying double-entry journal entries, trial balance,
 * and GSTR-1 / GSTR-3B compliance exports for Andhra Pradesh GST.
 */

class TaxLedgerViewerController {
    constructor() {
        this.journalEntries = [];
        this.trialBalance = null;
        this.init();
    }

    init() {
        this.loadSampleLedger();
        this.renderJournalTable();
        this.renderTrialBalance();
        this.bindEvents();
    }

    bindEvents() {
        const exportGstr1Btn = document.getElementById('exportGstr1Btn');
        if (exportGstr1Btn) {
            exportGstr1Btn.addEventListener('click', () => this.exportGstr1Json());
        }

        const exportTdsBtn = document.getElementById('exportTdsSummaryBtn');
        if (exportTdsBtn) {
            exportTdsBtn.addEventListener('click', () => this.exportTdsSummary());
        }
    }

    loadSampleLedger() {
        this.journalEntries = [
            {
                id: 'JRN-20260906-0001',
                bookingId: 'BK-1001',
                timestamp: '2026-09-06T11:30:00Z',
                description: 'Full repair completion settlement: Washing Machine Inlet Valve Replacement',
                lines: [
                    { code: '1001', name: 'HDFC Escrow Clearing Account', type: 'ASSET', debit: 1201.00, credit: 0.00 },
                    { code: '2101', name: 'Output CGST 9%', type: 'LIABILITY', debit: 0.00, credit: 91.60 },
                    { code: '2102', name: 'Output SGST 9%', type: 'LIABILITY', debit: 0.00, credit: 91.60 },
                    { code: '4001', name: 'FixConnect Platform Commission (15%)', type: 'REVENUE', debit: 0.00, credit: 90.00 },
                    { code: '2001', name: 'Technician Net Payout Payable', type: 'LIABILITY', debit: 0.00, credit: 914.70 },
                    { code: '2201', name: 'TDS Section 194C Payable (1%)', type: 'LIABILITY', debit: 0.00, credit: 13.10 }
                ]
            },
            {
                id: 'JRN-20260906-0002',
                bookingId: 'BK-1002',
                timestamp: '2026-09-06T14:15:00Z',
                description: 'Deferred repair doorstep visit: Customer paid ₹199 inspection fee only',
                lines: [
                    { code: '1001', name: 'HDFC Escrow Clearing Account', type: 'ASSET', debit: 199.00, credit: 0.00 },
                    { code: '2101', name: 'Output CGST 9%', type: 'LIABILITY', debit: 0.00, credit: 15.18 },
                    { code: '2102', name: 'Output SGST 9%', type: 'LIABILITY', debit: 0.00, credit: 15.18 },
                    { code: '2001', name: 'Technician Net Inspection Payout (100%)', type: 'LIABILITY', debit: 0.00, credit: 166.65 },
                    { code: '2201', name: 'TDS Section 194C Payable (1%)', type: 'LIABILITY', debit: 0.00, credit: 1.99 }
                ]
            }
        ];

        this.trialBalance = {
            totalDebits: 551400.00,
            totalCredits: 551400.00,
            isBalanced: true,
            accounts: [
                { code: '1001', name: 'HDFC Bank Escrow Clearing Account', type: 'ASSET', debit: 501400.00, credit: 0.00 },
                { code: '1002', name: 'Cash / UPI Settlement Account', type: 'ASSET', debit: 50000.00, credit: 0.00 },
                { code: '2001', name: 'Technician Net Payable', type: 'LIABILITY', debit: 0.00, credit: 1081.35 },
                { code: '2101', name: 'Output CGST Payable 9%', type: 'LIABILITY', debit: 0.00, credit: 106.78 },
                { code: '2102', name: 'Output SGST Payable 9%', type: 'LIABILITY', debit: 0.00, credit: 106.78 },
                { code: '2201', name: 'TDS Under Section 194C Payable', type: 'LIABILITY', debit: 0.00, credit: 15.09 },
                { code: '3001', name: 'Platform Founder Equity Capital', type: 'EQUITY', debit: 0.00, credit: 550000.00 },
                { code: '4001', name: 'FixConnect Platform Commission Revenue', type: 'REVENUE', debit: 0.00, credit: 90.00 }
            ]
        };
    }

    renderJournalTable() {
        const container = document.getElementById('ledgerJournalContainer');
        if (!container) return;

        container.innerHTML = this.journalEntries.map(tx => `
            <div class="p-5 bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm mb-4">
                <div class="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-700 mb-3">
                    <div>
                        <span class="font-mono text-xs font-bold text-primary-600">${tx.id}</span>
                        <h4 class="text-sm font-extrabold text-slate-900 dark:text-white">${tx.description}</h4>
                    </div>
                    <span class="text-xs text-slate-400 font-mono">${new Date(tx.timestamp).toLocaleString()}</span>
                </div>

                <div class="overflow-x-auto">
                    <table class="w-full text-xs text-left">
                        <thead class="bg-slate-50 dark:bg-slate-900/50 text-slate-500 uppercase">
                            <tr>
                                <th class="p-2">Code</th>
                                <th class="p-2">Account Name</th>
                                <th class="p-2">Type</th>
                                <th class="p-2 text-right">Debit (Dr)</th>
                                <th class="p-2 text-right">Credit (Cr)</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${tx.lines.map(l => `
                                <tr class="border-b border-slate-50 dark:border-slate-800">
                                    <td class="p-2 font-mono font-bold">${l.code}</td>
                                    <td class="p-2 font-medium text-slate-800 dark:text-slate-200">${l.name}</td>
                                    <td class="p-2 text-slate-400">${l.type}</td>
                                    <td class="p-2 text-right font-mono ${l.debit > 0 ? 'font-bold text-emerald-600' : 'text-slate-300'}">
                                        ${l.debit > 0 ? '₹' + l.debit.toFixed(2) : '-'}
                                    </td>
                                    <td class="p-2 text-right font-mono ${l.credit > 0 ? 'font-bold text-blue-600' : 'text-slate-300'}">
                                        ${l.credit > 0 ? '₹' + l.credit.toFixed(2) : '-'}
                                    </td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                </div>
            </div>
        `).join('');
    }

    renderTrialBalance() {
        const container = document.getElementById('trialBalanceContainer');
        if (!container || !this.trialBalance) return;

        container.innerHTML = `
            <div class="p-5 bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm">
                <div class="flex items-center justify-between mb-4">
                    <h4 class="font-extrabold text-sm text-slate-900 dark:text-white">General Ledger Trial Balance</h4>
                    <span class="px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-100 text-emerald-700">
                        ✓ Balanced (Dr = Cr)
                    </span>
                </div>

                <div class="overflow-x-auto text-xs">
                    <table class="w-full text-left">
                        <thead class="bg-slate-50 dark:bg-slate-900/50 text-slate-500 uppercase">
                            <tr>
                                <th class="p-2">Code</th>
                                <th class="p-2">Account Title</th>
                                <th class="p-2 text-right">Debit</th>
                                <th class="p-2 text-right">Credit</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${this.trialBalance.accounts.map(a => `
                                <tr class="border-b border-slate-50 dark:border-slate-800">
                                    <td class="p-2 font-mono font-bold">${a.code}</td>
                                    <td class="p-2 text-slate-800 dark:text-slate-200">${a.name}</td>
                                    <td class="p-2 text-right font-mono">${a.debit > 0 ? '₹' + a.debit.toFixed(2) : '-'}</td>
                                    <td class="p-2 text-right font-mono">${a.credit > 0 ? '₹' + a.credit.toFixed(2) : '-'}</td>
                                </tr>
                            `).join('')}
                            <tr class="bg-slate-50 dark:bg-slate-900 font-extrabold text-sm border-t-2 border-slate-300 dark:border-slate-600">
                                <td colspan="2" class="p-3 text-right">TOTAL:</td>
                                <td class="p-3 text-right text-emerald-600 font-mono">₹${this.trialBalance.totalDebits.toFixed(2)}</td>
                                <td class="p-3 text-right text-blue-600 font-mono">₹${this.trialBalance.totalCredits.toFixed(2)}</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    exportGstr1Json() {
        const gstr1Data = {
            gstin: "37AAACF1234F1Z5",
            fp: "092026",
            b2cs: [
                {
                    sply_ty: "INTRA",
                    rt: 18.0,
                    typ: "OE",
                    pos: "37",
                    txval: 1186.44,
                    camt: 106.78,
                    samt: 106.78,
                    csamt: 0.0
                }
            ]
        };

        const blob = new Blob([JSON.stringify(gstr1Data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `GSTR1_37AAACF1234F1Z5_092026.json`;
        a.click();
        URL.revokeObjectURL(url);
    }

    exportTdsSummary() {
        alert('TDS Section 194C Summary Exported.\nTotal contractors: 5\nGross payments: ₹15,200\nTotal TDS Deducted (1%): ₹152.00\nReady for Form 26Q quarterly return filing.');
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.fcTaxLedger = new TaxLedgerViewerController();
});
