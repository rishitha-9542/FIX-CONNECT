/**
 * FixConnect Finance Reconciliation Workbench Controller
 */
(function () {
    'use strict';

    function resolveApiBaseUrl() {
        if (typeof window === 'undefined') return 'http://127.0.0.1:5000/api';
        const origin = window.location.origin;
        if (!origin || origin === 'null' || window.location.protocol === 'file:') {
            return 'http://127.0.0.1:5000/api';
        }
        return `${origin}/api`;
    }

    function escapeHtml(value) {
        return String(value ?? '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function authHeaders() {
        const token = typeof sessionStorage !== 'undefined'
            ? sessionStorage.getItem('fixconnect_access_token')
            : null;
        return {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
        };
    }

    class FinanceReconWorkbench {
        showAlert(message, type = 'info') {
            const box = document.getElementById('reconAlert');
            if (!box) return;
            box.className = `alert alert-${type} mb-3`;
            box.textContent = message;
            box.style.display = 'block';
        }

        async apiFetch(path, options = {}) {
            const resp = await fetch(`${resolveApiBaseUrl()}${path}`, {
                ...options,
                headers: { ...authHeaders(), ...(options.headers || {}) },
            });
            const json = await resp.json().catch(() => ({}));
            if (!resp.ok || json.success === false) {
                throw new Error(json.message || `HTTP ${resp.status}`);
            }
            return json.data;
        }

        async loadNotes() {
            const data = await this.apiFetch('/finance-recon/notes');
            const rows = data?.notes || [];
            document.getElementById('notesList').innerHTML = rows.map((n) => `
                <div class="border-bottom py-1">
                    <strong>${escapeHtml(n.note_number)}</strong> (${escapeHtml(n.note_type)}) — Ref ${escapeHtml(n.reference_invoice_number)} — Total Rs ${escapeHtml(n.total_note_amount)}
                </div>
            `).join('') || 'No credit/debit notes issued yet.';
        }

        async loadMatches() {
            const data = await this.apiFetch('/finance-recon/bank-matches');
            const rows = data?.matches || [];
            document.getElementById('matchesList').innerHTML = rows.map((m) => `
                <div class="border-bottom py-1">
                    <strong>${escapeHtml(m.statement_ref)}</strong> -> ${escapeHtml(m.match_status)} (Var Rs ${escapeHtml(m.variance_amount)})
                </div>
            `).join('') || 'No bank statement matches recorded yet.';
        }

        async computeGstr3b() {
            const gOut = document.getElementById('numOutputGst').value;
            const itc = document.getElementById('numPurchaseItc').value;
            const res = await this.apiFetch(`/finance-recon/gstr3b/summary?gross_output_gst=${encodeURIComponent(gOut)}&eligible_purchase_itc=${encodeURIComponent(itc)}`);
            document.getElementById('gstr3bSummaryBox').textContent =
                `Gross Output GST: Rs ${res.gross_output_gst} | Credit Notes (-): Rs ${res.credit_notes_gst_reduction} | ` +
                `Debit Notes (+): Rs ${res.debit_notes_gst_addition} | Net Liability: Rs ${res.net_output_gst_liability} | ` +
                `ITC Utilized: Rs ${res.itc_utilized} | Cash Payable: Rs ${res.net_cash_gst_payable}`;
        }

        bindEvents() {
            document.getElementById('gstr3bForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                try {
                    await this.computeGstr3b();
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('noteIssueForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                try {
                    const note = await this.apiFetch('/finance-recon/notes', {
                        method: 'POST',
                        body: JSON.stringify({
                            note_type: document.getElementById('selNoteType').value,
                            reason_code: document.getElementById('selNoteReason').value,
                            reference_invoice_number: document.getElementById('txtRefInvoice').value,
                            taxable_adjustment: document.getElementById('numNoteTaxable').value,
                        }),
                    });
                    ev.target.reset();
                    this.showAlert(`Issued ${note.note_number}.`, 'success');
                    await Promise.all([this.loadNotes(), this.computeGstr3b()]);
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('bankMatchForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                try {
                    const row = await this.apiFetch('/finance-recon/bank-matches', {
                        method: 'POST',
                        body: JSON.stringify({
                            statement_ref: document.getElementById('txtStmtRef').value,
                            ledger_reference_id: document.getElementById('txtLedgerRef').value,
                            txn_date: document.getElementById('txtTxnDate').value,
                            bank_amount: document.getElementById('numBankAmt').value,
                            ledger_amount: document.getElementById('numLedgerAmt').value,
                        }),
                    });
                    ev.target.reset();
                    this.showAlert(`Matched ${row.statement_ref}: ${row.match_status}.`, 'success');
                    await this.loadMatches();
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('btnExportReconCsv')?.addEventListener('click', () => {
                window.open(`${resolveApiBaseUrl()}/finance-recon/bank-matches.csv`, '_blank');
            });
        }

        async init() {
            this.bindEvents();
            try {
                await Promise.all([this.loadNotes(), this.loadMatches(), this.computeGstr3b()]);
            } catch (err) {
                this.showAlert(err.message, 'danger');
            }
        }
    }

    if (typeof document !== 'undefined') {
        document.addEventListener('DOMContentLoaded', () => {
            const ctrl = new FinanceReconWorkbench();
            ctrl.init();
        });
    }
})();
